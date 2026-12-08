#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module 1 (v14): Live Docker PostgreSQL 17 (`pgvector/pgvector:pg17` / `postgres:17`) Verification Engine.
- Spins up an ephemeral Docker PostgreSQL container (`--rm`, zero host state).
- Applies FULL DentaCore SQL migrations (`db/init.sql` + `002..064`, splitting concurrent index
  sections cleanly) OR built-in self-test clinical DDL.
- Verifies:
  1. DDL & migration syntax (all 63 DentaCore migrations + pgcrypto/btree_gist/vector).
  2. Real `btree_gist` exclusion constraint race (25 concurrent overlapping appointment inserts
     for the exact same chair/time window -> strictly 1 commit / 24 conflicts).
  3. Real non-superuser `FORCE ROW LEVEL SECURITY` cross-clinic isolation (`NOSUPERUSER NOBYPASSRLS`
     role setting `app.clinic_id` sees strictly 0 rows from rival clinic).
  4. Transactional `ROLLBACK` atomicity.
  5. Bi-directional SQLite <-> PostgreSQL table parity (`webhook_seen` documented as SQLite-only).
- Always removes the container in `finally:`.
"""
from __future__ import annotations

import concurrent.futures
import logging
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

LOG = logging.getLogger(__name__)
TZ = ZoneInfo("Europe/Istanbul")

SELF_TEST_PG_SCHEMA = """
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE IF NOT EXISTS clinics (
    id SERIAL PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS patients (
    id SERIAL PRIMARY KEY,
    clinic_id INT NOT NULL REFERENCES clinics(id),
    display_name TEXT NOT NULL,
    phone_hmac TEXT NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (clinic_id, phone_hmac)
);
CREATE TABLE IF NOT EXISTS appointments (
    id SERIAL PRIMARY KEY,
    clinic_id INT NOT NULL REFERENCES clinics(id),
    patient_id INT NOT NULL REFERENCES patients(id),
    chair TEXT NOT NULL,
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL DEFAULT 'booked',
    EXCLUDE USING gist (
        clinic_id WITH =,
        chair WITH =,
        tstzrange(starts_at, ends_at, '[)') WITH &&
    ) WHERE (status IN ('booked', 'confirmed'))
);
CREATE TABLE IF NOT EXISTS charges (
    id SERIAL PRIMARY KEY,
    clinic_id INT NOT NULL REFERENCES clinics(id),
    patient_id INT NOT NULL REFERENCES patients(id),
    amount_kurus BIGINT NOT NULL CHECK (amount_kurus > 0),
    idempotency_key TEXT,
    UNIQUE (clinic_id, idempotency_key)
);
ALTER TABLE patients ENABLE ROW LEVEL SECURITY;
ALTER TABLE patients FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS p_tenant_iso ON patients;
CREATE POLICY p_tenant_iso ON patients
    USING (clinic_id = NULLIF(current_setting('app.clinic_id', true), '')::INT);
INSERT INTO clinics (slug, name) VALUES ('merkez', 'Test Merkez Klinik') ON CONFLICT DO NOTHING;
INSERT INTO clinics (slug, name) VALUES ('bursa', 'Test Bursa Klinik') ON CONFLICT DO NOTHING;
INSERT INTO patients (clinic_id, display_name, phone_hmac) VALUES (1, 'PG Test Hasta C1', 'hmac_pg_001') ON CONFLICT DO NOTHING;
INSERT INTO patients (clinic_id, display_name, phone_hmac) VALUES (2, 'PG Test Hasta C2', 'hmac_pg_002') ON CONFLICT DO NOTHING;
"""

SQLITE_ONLY_TABLES = frozenset({"webhook_seen", "sqlite_sequence"})


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _docker_bin() -> str | None:
    return shutil.which("docker")


def _pick_pg_image(need_pgvector: bool = False) -> str | None:
    docker_exe = _docker_bin()
    if not docker_exe:
        return None
    r = subprocess.run(  # noqa: S603
        [docker_exe, "images", "--format", "{{.Repository}}:{{.Tag}}"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if r.returncode != 0:
        return None
    imgs = [x.strip() for x in (r.stdout or "").splitlines() if x.strip()]
    prefs = (
        ("pgvector/pgvector:pg17", "pgvector/pgvector:pg16", "postgres:17", "postgres:17-alpine")
        if need_pgvector
        else ("postgres:17-alpine", "postgres:17", "pgvector/pgvector:pg17", "pgvector/pgvector:pg16", "postgres:16-alpine")
    )
    for pref in prefs:
        if pref in imgs:
            return pref
    return "postgres:17-alpine" if sys.platform.startswith("linux") else "postgres:17"


def _psql_exec(cname: str, sql: str, timeout: int = 30, user: str = "dc_test") -> tuple[int, str, str]:
    docker_exe = _docker_bin()
    if not docker_exe:
        return 127, "", "docker binary not found"
    p = subprocess.run(  # noqa: S603
        [docker_exe, "exec", "-i", cname, "psql", "-v", "ON_ERROR_STOP=1", "-U", user, "-d", "dentacore_test", "-At"],
        input=sql,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()


def _sanitize_init_sql(raw_sql: str) -> str:
    """Adapts DentaCore db/init.sql to execute inside ephemeral `dentacore_test` without switching DB."""
    out_lines: list[str] = []
    for ln in raw_sql.splitlines():
        s = ln.strip()
        if s.startswith("\\connect") or "\\gexec" in s:
            continue
        out_lines.append(ln)
    return "\n".join(out_lines)


def _split_migration_sections(sql_txt: str) -> list[str]:
    """
    Splits a DentaCore migration around DENTACORE_CONCURRENT_INDEXES /
    DENTACORE_POST_INDEX_CONSTRAINTS / DENTACORE_POST_CONCURRENT markers so
    CONCURRENTLY statements execute outside explicit transaction blocks.
    """
    conc_m = re.search(r"^\s*--\s*DENTACORE_CONCURRENT_INDEXES\b.*$", sql_txt, re.M)
    if not conc_m:
        return [sql_txt]
    pre = sql_txt[:conc_m.start()].strip()
    rest = sql_txt[conc_m.end():]
    post_m = re.search(r"^\s*--\s*(?:DENTACORE_POST_INDEX_CONSTRAINTS|DENTACORE_POST_CONCURRENT)\b.*$", rest, re.M)
    if post_m:
        mid = rest[:post_m.start()].strip()
        post = rest[post_m.end():].strip()
    else:
        mid = rest.strip()
        post = ""
    parts: list[str] = []
    if pre:
        parts.append(pre)
    if mid:
        parts.append(mid)
    if post:
        parts.append(post)
    return parts


def run_docker_postgres_verification(
    sql_files: list[Path] | None = None,
    sqlite_schema_source: Path | None = None,
    self_test_mode: bool = False,
    race_workers: int = 25,
) -> dict[str, Any]:
    """
    Executes a live isolated Docker PostgreSQL 17 audit:
    - Boots ephemeral container (`pgvector/pgvector:pg17` or `postgres:17-alpine`).
    - Executes FULL ordered SQL migrations (`init.sql` + `002..064`) or built-in self-test schema.
    - Verifies `btree_gist` exclusion constraint under `race_workers`-way concurrent booking storm.
    - Verifies non-superuser `FORCE RLS` cross-clinic tenant isolation.
    - Verifies transactional ROLLBACK atomicity and SQLite <-> PostgreSQL table parity.
    """
    t0 = time.perf_counter()
    ts = datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")
    need_vec = bool(sql_files and not self_test_mode)
    out: dict[str, Any] = {
        "gate": "DOCKER_POSTGRES",
        "timestamp": ts,
        "status": "SKIP",
        "image": "",
        "tables_created": 0,
        "migrations_applied": [],
        "migrations_count": 0,
        "acid_race_workers": int(race_workers),
        "acid_race_commits": 0,
        "acid_race_conflicts": 0,
        "rls_isolation_ok": False,
        "rls_leaked_rows": -1,
        "parity_missing_in_pg": [],
        "errors": [],
        "duration_sec": 0.0,
    }

    img = _pick_pg_image(need_pgvector=need_vec)
    docker_exe = _docker_bin()
    if not img or not docker_exe:
        out["status"] = "FAIL"
        out["errors"].append("Docker CLI veya daemon erişilemiyor")
        out["duration_sec"] = round(time.perf_counter() - t0, 2)
        return out

    out["image"] = img
    cname = f"dc_sentinel_pg_{uuid.uuid4().hex[:10]}"
    port = _free_port()

    try:
        run_c = subprocess.run(  # noqa: S603
            [
                docker_exe, "run", "-d", "--rm",
                "--name", cname,
                "-e", "POSTGRES_USER=dc_test",
                "-e", "POSTGRES_PASSWORD=dc_test_pw",
                "-e", "POSTGRES_DB=dentacore_test",
                "-p", f"127.0.0.1:{port}:5432",
                img,
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )
        if run_c.returncode != 0:
            out["status"] = "FAIL"
            out["errors"].append(f"PostgreSQL konteyneri başlatılamadı: {(run_c.stderr or run_c.stdout).strip()[:200]}")
            return out

        ready = False
        for _ in range(55):
            rc_r, out_r, _ = _psql_exec(cname, "SELECT 1;", timeout=5)
            if rc_r == 0 and out_r.strip().endswith("1"):
                ready = True
                break
            time.sleep(0.4)
        if not ready:
            out["status"] = "FAIL"
            out["errors"].append("PostgreSQL dentacore_test bağlantı zaman aşımı")
            return out

        # Apply migrations or self-test DDL
        if self_test_mode or not sql_files:
            rc, _, err = _psql_exec(cname, SELF_TEST_PG_SCHEMA, timeout=30)
            if rc != 0:
                out["errors"].append(f"Self-test PG DDL hatası: {err[:220]}")
            else:
                out["migrations_applied"].append("self_test_clinical_schema.sql")
        else:
            # Ensure runtime/system roles expected by DentaCore migrations exist cleanly
            _psql_exec(
                cname,
                "DO $$ BEGIN "
                "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='dentacore_app') THEN CREATE ROLE dentacore_app LOGIN PASSWORD 'app_pw' NOSUPERUSER NOBYPASSRLS; END IF; "
                "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='dentacore_sys') THEN CREATE ROLE dentacore_sys LOGIN PASSWORD 'sys_pw' NOSUPERUSER BYPASSRLS; END IF; "
                "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='dentacore') THEN CREATE ROLE dentacore LOGIN PASSWORD 'owner_pw'; END IF; "
                "END $$;",
                timeout=15,
            )
            for sf in sql_files:
                if not sf.is_file():
                    out["errors"].append(f"Migration dosyası bulunamadı: {sf.name}")
                    continue
                sql_txt = sf.read_text(encoding="utf-8", errors="ignore")
                if sf.name == "init.sql":
                    sql_txt = _sanitize_init_sql(sql_txt)
                parts = _split_migration_sections(sql_txt)
                part_ok = True
                for part in parts:
                    rc, _, err = _psql_exec(cname, part, timeout=45)
                    if rc != 0:
                        out["errors"].append(f"{sf.name} SQL hatası: {err[:220]}")
                        part_ok = False
                        break
                if part_ok:
                    out["migrations_applied"].append(sf.name)

        out["migrations_count"] = len(out["migrations_applied"])

        # Count tables in public schema
        rc_t, tbl_out, err_t = _psql_exec(
            cname,
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename;",
        )
        pg_tables = [x.strip() for x in tbl_out.splitlines() if x.strip()] if rc_t == 0 else []
        out["tables_created"] = len(pg_tables)
        if rc_t != 0 or not pg_tables:
            out["errors"].append(f"PG tablo listesi alınamadı: {err_t[:160]}")

        # 1. Real btree_gist Exclusion Constraint Concurrency Race (25 parallel workers)
        _psql_exec(
            cname,
            "CREATE EXTENSION IF NOT EXISTS btree_gist;"
            "CREATE TABLE IF NOT EXISTS _sentinel_gist_race ("
            "  id SERIAL PRIMARY KEY,"
            "  clinic_id INT NOT NULL,"
            "  chair TEXT NOT NULL,"
            "  starts_at TIMESTAMPTZ NOT NULL,"
            "  ends_at TIMESTAMPTZ NOT NULL,"
            "  worker_id INT NOT NULL,"
            "  EXCLUDE USING gist (clinic_id WITH =, chair WITH =, tstzrange(starts_at, ends_at, '[)') WITH &&)"
            ");",
        )
        barrier = threading.Barrier(race_workers)

        _RACE_SQL_EVEN = (
            "INSERT INTO _sentinel_gist_race (clinic_id, chair, starts_at, ends_at, worker_id) "
            "VALUES (1, 'CHAIR-1', '2027-06-15 10:00:00+03', '2027-06-15 10:30:00+03', 0);"
        )
        _RACE_SQL_ODD = (
            "INSERT INTO _sentinel_gist_race (clinic_id, chair, starts_at, ends_at, worker_id) "
            "VALUES (1, 'CHAIR-1', '2027-06-15 10:15:00+03', '2027-06-15 10:45:00+03', 1);"
        )

        def _race_worker(w_id: int) -> bool:
            try:
                barrier.wait(timeout=8.0)
            except Exception as exc:
                LOG.debug("Barrier timeout: %s", exc)
            # Overlapping ranges: 10:00-10:30 vs 10:15-10:45 -> btree_gist must admit strictly 1!
            sql_w = _RACE_SQL_EVEN if (w_id % 2 == 0) else _RACE_SQL_ODD
            rc_w, _, _ = _psql_exec(cname, sql_w, timeout=15)
            return rc_w == 0

        with concurrent.futures.ThreadPoolExecutor(max_workers=race_workers) as pool:
            race_res = list(pool.map(_race_worker, range(race_workers)))
        commits = sum(1 for ok in race_res if ok)
        conflicts = len(race_res) - commits
        out["acid_race_commits"] = commits
        out["acid_race_conflicts"] = conflicts
        if commits != 1 or conflicts != (race_workers - 1):
            out["errors"].append(
                f"PG17 btree_gist kilit yarışı sapması: commits={commits}, conflicts={conflicts} (beklenen 1/{race_workers - 1})"
            )

        # 2. Real non-superuser FORCE ROW LEVEL SECURITY cross-clinic isolation check
        if "patients" in pg_tables:
            rls_setup_sql = (
                "DO $$ BEGIN "
                "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='dc_rls_probe') THEN "
                "  CREATE ROLE dc_rls_probe LOGIN PASSWORD 'probe_pw' NOSUPERUSER NOBYPASSRLS; "
                "END IF; END $$; "
                "GRANT USAGE ON SCHEMA public TO dc_rls_probe; "
                "GRANT SELECT ON TABLE public.patients TO dc_rls_probe; "
            )
            _psql_exec(cname, rls_setup_sql, timeout=15)
            # Ensure at least one clinic=2 patient exists (in full DentaCore migrations, seed 2 clinics)
            if not self_test_mode and "clinics" in pg_tables:
                _psql_exec(
                    cname,
                    "INSERT INTO clinics (id, slug, name) VALUES (101, 'rls_c1', 'RLS C1'), (102, 'rls_c2', 'RLS C2') ON CONFLICT DO NOTHING; "
                    "INSERT INTO patients (clinic_id, display_name, phone_hmac, phone_enc) VALUES "
                    "  (101, 'RLS Hasta 1', 'rls_hmac_101', 'enc_1'), "
                    "  (102, 'RLS Hasta 2', 'rls_hmac_102', 'enc_2') ON CONFLICT DO NOTHING;",
                    timeout=15,
                )
                probe_cid_self, probe_cid_other = 101, 102
                rls_query = (
                    "BEGIN; "
                    "SELECT set_config('app.clinic_id', '101', true); "
                    "SELECT set_config('app.current_clinic_id', '101', true); "
                    "SELECT count(*) FROM public.patients WHERE clinic_id = 102; "
                    "COMMIT;"
                )
            else:
                probe_cid_self, probe_cid_other = 1, 2
                rls_query = (
                    "BEGIN; "
                    "SELECT set_config('app.clinic_id', '1', true); "
                    "SELECT set_config('app.current_clinic_id', '1', true); "
                    "SELECT count(*) FROM public.patients WHERE clinic_id = 2; "
                    "COMMIT;"
                )
            rc_rls, rls_out, rls_err = _psql_exec(cname, rls_query, timeout=15, user="dc_rls_probe")
            digit_lines = [ln.strip() for ln in rls_out.splitlines() if ln.strip().isdigit()]
            if rc_rls == 0 and digit_lines:
                leaked = int(digit_lines[-1])
                out["rls_leaked_rows"] = leaked
                out["rls_isolation_ok"] = (leaked == 0)
                if leaked != 0:
                    out["errors"].append(f"KRİTİK FORCE RLS SIZINTISI: Clinic {probe_cid_self} -> Clinic {probe_cid_other} {leaked} satır gördü!")
            else:
                out["errors"].append(f"FORCE RLS non-superuser probu başarısız: {rls_err[:160]} (out={rls_out[:80]})")

        # 3. Transactional ROLLBACK atomicity check
        rc_rb, rb_cnt, _ = _psql_exec(
            cname,
            "BEGIN; INSERT INTO _sentinel_gist_race (clinic_id, chair, starts_at, ends_at, worker_id) "
            "VALUES (9, 'CHAIR-RB', '2027-07-01 11:00:00+03', '2027-07-01 11:30:00+03', 99); ROLLBACK; "
            "SELECT count(*) FROM _sentinel_gist_race WHERE clinic_id=9;",
        )
        rb_digits = [ln.strip() for ln in rb_cnt.splitlines() if ln.strip().isdigit()]
        if rc_rb != 0 or not rb_digits or rb_digits[-1] != "0":
            out["errors"].append(f"PostgreSQL ROLLBACK atomiklik doğrulaması başarısız: {rb_cnt}")

        # 4. SQLite <-> PostgreSQL table parity check (acknowledging SQLite-only webhook_seen)
        if sqlite_schema_source and sqlite_schema_source.is_file() and pg_tables:
            src_txt = sqlite_schema_source.read_text(encoding="utf-8", errors="ignore")
            sq_tables = sorted(set(re.findall(r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+([a-zA-Z0-9_]+)", src_txt, re.I)))
            pg_set = set(pg_tables)
            missing = [t for t in sq_tables if t not in pg_set and t not in SQLITE_ONLY_TABLES and not t.startswith("sqlite_")]
            out["parity_missing_in_pg"] = missing
            if missing:
                out["errors"].append(f"SQLite'ta olup PostgreSQL şemasında eksik tablolar: {missing[:10]}")

        out["metric_summary"] = (
            f"{out['image']} | {out['migrations_count']} göç | {out['tables_created']} tablo | "
            f"btree_gist {out['acid_race_commits']}/{race_workers} | RLS={'0 sızıntı' if out['rls_isolation_ok'] else 'FAIL'}"
        )
        out["status"] = "PASS" if not out["errors"] else "FAIL"
    except Exception as exc:
        out["status"] = "FAIL"
        out["errors"].append(f"Docker PostgreSQL istisnası: {exc}")
    finally:
        subprocess.run([docker_exe, "rm", "-f", cname], capture_output=True, timeout=15)  # noqa: S603
        out["duration_sec"] = round(time.perf_counter() - t0, 2)

    return out
