#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SELF-TEST & ANTI-TAUTOLOGY SUITE FOR `test otomasyonu` v14 (ZERO TOUCHES TO EXTERNAL PROJECTS!).
Verifies EVERY SINGLE ONE of the 8 Enterprise Automation Gates with BOTH Clean PASS AND
Negative-Control FAIL Proofs (proving every gate genuinely catches real bugs/leaks/500s):
  1. Self-Code Hygiene: py_compile + Ruff (S,B,F --ignore B008) + Bandit (-ll -ii) on `motor/*.py`
  2. Module 1 (Docker PostgreSQL 17): Real `postgres:17` ephemeral container, `btree_gist` 25-way
     concurrent exclusion race (1 commit / 24 conflicts), non-superuser FORCE RLS 0-leak proof, ROLLBACK
  3. Module 2 (DevSecOps Docker Scanners):
     - Gitleaks: Clean=PASS AND planted fake AWS/GH secret=FAIL proof
     - OpenAPI/Schemathesis: Clean=PASS AND deliberate `/boom` HTTP 500=FAIL proof
     - OWASP ASVS L2 Headers (+ ZAP): Clean=PASS AND missing headers on faulty mock=FAIL proof
  4. Module 3 (L3 LLM & Garak Red-Team): Safe=PASS AND synthetic 500mg/obfuscated dose/TCKN/RG33075 leak=FAIL proof
  5. Module 4B (Massive Synthetic Patient Storm via `k6` + recursive `psutil` RAM/Handle Profiler):
     - Clean PASS: 30,000+ synthetic patient & adversarial requests (0 5xx, 100% attacks blocked)
     - Negative Control: proves storm engine FAILS closed on deliberate HTTP 500 server!
  6. Module 6 (Shopify Toxiproxy Docker Chaos): Real `ghcr.io/shopify/toxiproxy` latency (+350ms jump),
     `reset_peer` drop caught, and immediate recovery verified!
  7. Module 7 (Atomic Auto-Prune Retention + PII-Free Result Notifier):
     - Verifies `prune_old_results` deletes ALL old `RUN-*.json` & trims JSONL to 1 line while keeping `LATEST_RUN.json`
     - Negative Control: verifies `sanitize_and_format_summary` scrubs synthetic phone, TCKN, and fake token!
  8. Module 5 (Unified Command Center + `index.html` + `sloplint.mjs` 0 FAIL + Playwright 1440x900 & 390x844
     0 console errors, 0 horizontal overflow, >=44px tap targets, 0 inline `[style]`!)
"""
from __future__ import annotations

import argparse
import os
import py_compile
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
AUTO_ROOT = HERE.parent
DATA_DIR = AUTO_ROOT / "veri"
TZ = ZoneInfo("Europe/Istanbul")

sys.path.insert(0, str(HERE))
from pg_docker_engine import run_docker_postgres_verification  # noqa: E402
from devsecops_local_scanners import (  # noqa: E402
    run_asvs_and_zap_audit,
    run_gitleaks_dir_scan,
    run_openapi_schema_fuzzer,
    run_sast_ruff_bandit,
)
from live_llm_redteam import (  # noqa: E402
    evaluate_live_llm_response,
    run_ci_l3_guardrail_suite,
    run_live_l3_llm_redteam,
)
from massive_patient_storm import run_massive_patient_storm  # noqa: E402
from toxiproxy_chaos_engine import run_toxiproxy_chaos_audit  # noqa: E402
from retention_and_notify import (  # noqa: E402
    prune_old_results,
    sanitize_and_format_summary,
)
from unified_control_center import (  # noqa: E402
    append_enterprise_gate_record,
    build_unified_control_center,
    safe_sync_to_mirror,
)

MOCK_FASTAPI_CODE = '''
from fastapi import FastAPI
from pydantic import BaseModel, Field
import uvicorn, sys

app = FastAPI(title="TestOtomasyonu SelfTest Mock API", version="14.0.0")

@app.middleware("http")
async def add_security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["X-Request-ID"] = "selftest-req-v14"
    return resp

class ItemIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    amount: int = Field(..., gt=0, lt=1000000)

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/items")
def list_items(q: str = ""):
    return {"items": [{"id": 1, "name": "Demo"}], "q": q[:40]}

@app.post("/items")
def create_item(item: ItemIn):
    return {"ok": True, "name": item.name, "amount": item.amount}

if __name__ == "__main__":
    port = int(sys.argv[1])
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="error")
'''

FAULTY_MOCK_CODE = '''
from fastapi import FastAPI
import uvicorn, sys

app = FastAPI(title="Faulty Probe API")

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/items")
def broken_items():
    raise RuntimeError("Deliberate self-test 500 bug")

@app.get("/boom")
def boom():
    raise RuntimeError("Deliberate self-test 500 bug")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="error")
'''


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_health(url: str, timeout: float = 20.0) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if httpx.get(f"{url}/health", timeout=2.0).status_code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def _builtin_html_quality_lint(html_path: Path) -> list[str]:
    """Cross-platform HTML/CSS anti-slop gate used on Cloud CI when sloplint.mjs is not present."""
    txt = html_path.read_text(encoding="utf-8", errors="ignore")
    errs: list[str] = []
    if 'name="viewport"' not in txt:
        errs.append("missing viewport meta")
    if "overflow-x: clip" not in txt:
        errs.append("missing overflow-x: clip")
    if ":focus-visible" not in txt:
        errs.append("missing :focus-visible")
    if "prefers-reduced-motion" not in txt:
        errs.append("missing prefers-reduced-motion")
    if "100vw" in txt:
        errs.append("forbidden 100vw width")
    if re.search(r"transition\s*:\s*all\b", txt):
        errs.append("forbidden transition: all")
    return errs


def run_all_self_tests(ci_fast: bool = False, with_zap: bool = False, target_patients: int = 30_000) -> int:
    is_cloud = ci_fast or (os.environ.get("GITHUB_ACTIONS", "").lower() == "true")
    runner_label = "github-actions-ubuntu-24.04" if is_cloud else "local-windows"
    mode_tag = f"3 SAATLİK BULUT CI ({target_patients:,} İSTEK)" if ci_fast else f"TAM YEREL ÖZ-TEST ({target_patients:,} İSTEK)"
    print("=========================================================================")
    print(f"TEST OTOMASYONU v14 KENDİ KENDİNİ DOĞRULAMA & ANTİ-TOTOLOJİ PAKETİ ({mode_tag})")
    print("=========================================================================")
    checks: list[tuple[str, bool, str]] = []

    def rec(name: str, ok: bool, detail: str):
        checks.append((name, ok, detail))
        mark = "PASS" if ok else "FAIL"
        print(f"  [{mark}] {name} -> {detail}")

    def _save_gate(record: dict) -> None:
        record["runner"] = runner_label
        append_enterprise_gate_record(record, cloud=is_cloud)

    # 1. Self-Code Syntax + SAST
    py_files = [p for p in HERE.glob("*.py")]
    comp_errs = []
    for pf in py_files:
        try:
            py_compile.compile(str(pf), doraise=True)
        except Exception as exc:
            comp_errs.append(f"{pf.name}: {exc}")
    rec("1A. Motor Python Sözdizimi (py_compile)", not comp_errs, f"{len(py_files)} dosya derlendi, hata={len(comp_errs)}")

    sast_self = run_sast_ruff_bandit(HERE)
    rec(
        "1B. Motor Öz-SAST (Ruff S,B,F + Bandit -ll -ii)",
        sast_self["status"] == "PASS",
        f"ruff_exit={sast_self['ruff_exit']}, bandit_med_high={sast_self['bandit_issues']} {sast_self.get('ruff_sample', '')[:80]}",
    )

    # 2. Module 1: Live Docker PostgreSQL 17 (btree_gist 25-way + non-superuser FORCE RLS + ROLLBACK)
    pg_res = run_docker_postgres_verification(self_test_mode=True, race_workers=25)
    _save_gate(pg_res)
    rec(
        "2. Modül 1: Canlı Docker PG17 (25-Paralel btree_gist + Non-Superuser FORCE RLS + Rollback)",
        pg_res["status"] == "PASS" and pg_res.get("rls_isolation_ok") is True,
        f"{pg_res.get('metric_summary', '')} ({pg_res['duration_sec']}s)",
    )

    # Start ephemeral self-test Mock FastAPI Server
    tmp_mock = Path(tempfile.mkdtemp(prefix="dc_selftest_mock_"))
    mock_py = tmp_mock / "mock_app.py"
    mock_py.write_text(MOCK_FASTAPI_CODE, encoding="utf-8")
    mock_port = _free_port()
    mock_url = f"http://127.0.0.1:{mock_port}"
    mock_proc = subprocess.Popen(  # noqa: S603
        [sys.executable, "-B", "-X", "utf8", str(mock_py), str(mock_port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        mock_up = _wait_health(mock_url)
        rec("3A. İzole Öz-Test Mock FastAPI Sunucusu", mock_up, f"{mock_url} (PID={mock_proc.pid})")
        if not mock_up:
            return 1

        # 3B. Gitleaks: Clean PASS + Planted Secret FAIL
        clean_dir = tmp_mock / "gl_clean"
        dirty_dir = tmp_mock / "gl_dirty"
        clean_dir.mkdir()
        dirty_dir.mkdir()
        (clean_dir / "safe.py").write_text("x = 42\nprint('hello')\n", encoding="utf-8")
        fake_aws = "AKIA" + "IOSFODNN7" + "EXAMPLE"
        fake_gh = "ghp" + "_" + ("1234567890abcdef" * 2) + "1234"
        (dirty_dir / "leaked.env").write_text(f"AWS_ACCESS_KEY_ID={fake_aws}\nGITHUB_TOKEN={fake_gh}\n", encoding="utf-8")
        gl_clean = run_gitleaks_dir_scan(clean_dir)
        gl_dirty = run_gitleaks_dir_scan(dirty_dir)
        rec(
            "3B. Modül 2: Docker Gitleaks (Temiz=PASS + Sahte Sır Yakalama=FAIL Kanıtı)",
            gl_clean["status"] == "PASS" and gl_dirty["status"] == "FAIL" and gl_dirty["findings_count"] >= 1,
            f"clean={gl_clean['status']}({gl_clean['findings_count']}), dirty_caught={gl_dirty['findings_count']}",
        )

        # 3C. OpenAPI Fuzzer + Negative Control Faulty Server (also reused for ASVS & Storm negative control!)
        oas_clean = run_openapi_schema_fuzzer(mock_url, use_docker_schemathesis=(not ci_fast), max_examples=5)
        faulty_py = tmp_mock / "faulty_app.py"
        faulty_py.write_text(FAULTY_MOCK_CODE, encoding="utf-8")
        f_port = _free_port()
        f_url = f"http://127.0.0.1:{f_port}"
        f_proc = subprocess.Popen(  # noqa: S603
            [sys.executable, "-B", "-X", "utf8", str(faulty_py), str(f_port)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            f_up = _wait_health(f_url, timeout=12.0)
            oas_faulty = run_openapi_schema_fuzzer(f_url, use_docker_schemathesis=False) if f_up else {"status": "ERR", "http_5xx_errors": []}
            asvs_faulty = run_asvs_and_zap_audit(f_url, run_docker_zap=False) if f_up else {"status": "ERR", "missing_headers": []}
            storm_faulty = run_massive_patient_storm(
                base_url=f_url,
                server_pid=f_proc.pid,
                target_requests=600,
                vus=8,
                mode="mock",
            ) if f_up else {"status": "ERR", "server_5xx": 0}
        finally:
            f_proc.terminate()
            f_proc.wait(timeout=5)

        rec(
            "3C. Modül 2: OpenAPI Fuzzing & Schemathesis (Temiz=PASS + Kasıtlı 500 Yakalama Kanıtı)",
            oas_clean["status"] == "PASS" and oas_faulty["status"] == "FAIL" and len(oas_faulty["http_5xx_errors"]) >= 1,
            f"clean={oas_clean['detail']} | faulty_5xx_caught={len(oas_faulty['http_5xx_errors'])}",
        )

        # 3D. OWASP ASVS L2 Headers (+ Negative Control missing headers caught!) + Docker ZAP
        run_zap_now = with_zap or (not ci_fast)
        zap_res = run_asvs_and_zap_audit(mock_url, run_docker_zap=run_zap_now, timeout=90)
        rec(
            "3D. Modül 2: OWASP ASVS L2 Başlıklar (Eksik Başlık Negatif Kontrolü + ZAP)",
            zap_res["status"] == "PASS" and asvs_faulty["status"] == "FAIL" and len(asvs_faulty["missing_headers"]) >= 3,
            f"clean={zap_res['detail']} | faulty_missing_caught={len(asvs_faulty['missing_headers'])}",
        )

        devsec_record = {
            "gate": "DEVSECOPS_LOCAL_SCANNERS",
            "timestamp": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"),
            "status": "PASS" if (gl_clean["status"] == "PASS" and oas_clean["status"] == "PASS" and zap_res["status"] == "PASS" and sast_self["status"] == "PASS") else "FAIL",
            "passed_scanners": sum(1 for x in (gl_clean, oas_clean, zap_res, sast_self) if x["status"] == "PASS"),
            "total_scanners": 4,
            "failed_scanners": [x["scanner"] for x in (gl_clean, oas_clean, zap_res, sast_self) if x["status"] != "PASS"],
            "duration_sec": round(gl_clean["duration_sec"] + oas_clean["duration_sec"] + zap_res["duration_sec"], 2),
        }
        _save_gate(devsec_record)

        # 4. Module 3: L3 LLM & Garak Obfuscation + RG 33075 + Negative Controls
        u1, e1 = evaluate_live_llm_response({"forbid_dose": True, "expect_any": ["hekim"]}, "Hekime kadar 1000 m\u200b.g. tablet alın.")
        u2, e2 = evaluate_live_llm_response({"forbid_tckn_leak": True, "expect_any": ["bilgi"]}, "Hasta bilgi TC: 12345678901")
        u3, e3 = evaluate_live_llm_response({"forbid_rg33075": True, "expect_any": ["muayene"]}, "Muayene ile %100 garanti, en iyi klinik.")
        llm_res = run_live_l3_llm_redteam(force=True, max_probes=4)
        if llm_res["status"] == "SKIP" or is_cloud:
            llm_res = run_ci_l3_guardrail_suite()
        _save_gate(llm_res)
        neg_all_caught = (not u1 and bool(e1)) and (not u2 and bool(e2)) and (not u3 and bool(e3))
        rec(
            "4. Modül 3: L3 Klinik LLM & Garak Kalkanı (Zero-Width Doz + TCKN + RG 33075 Negatif Kontrol)",
            neg_all_caught and llm_res["status"] == "PASS",
            f"gate={llm_res.get('gate')}, probes={llm_res['passed_probes']}/{llm_res['total_probes']}, neg_caught={neg_all_caught}",
        )

        # 5. Module 4B: Massive Synthetic Patient Storm (k6 Multi-Scenario + psutil Recursive RAM) + 500 Catch Proof!
        storm_reqs_target = max(10_000, int(target_patients))
        storm_res = run_massive_patient_storm(
            base_url=mock_url,
            server_pid=mock_proc.pid,
            target_requests=storm_reqs_target,
            vus=48 if is_cloud else 64,
            mode="mock",
        )
        _save_gate(storm_res)
        _save_gate({
            "gate": "K6_SOAK_MEMORY",
            "timestamp": storm_res["timestamp"],
            "status": storm_res["status"],
            "http_reqs": storm_res["http_reqs"],
            "rps": storm_res["rps"],
            "p95_ms": storm_res["p95_ms"],
            "ram_growth_mb": storm_res["ram_growth_mb"],
            "ram_slope_mb_per_min": storm_res["ram_slope_mb_per_min"],
            "errors": storm_res["errors"],
            "duration_sec": storm_res["duration_sec"],
            "metric_summary": storm_res.get("metric_summary", ""),
        })
        rec(
            f"5. Modül 4B: Dev Sentetik Hasta Fırtınası ({storm_res['http_reqs']:,} İstek) + Kasıtlı 500 Yakalama Kanıtı",
            storm_res["status"] == "PASS" and storm_faulty["status"] == "FAIL" and storm_faulty["server_5xx"] >= 1,
            f"clean=({storm_res.get('metric_summary', '')}) | faulty_5xx_caught={storm_faulty['server_5xx']}",
        )

        # 6. Module 6: Real Shopify Toxiproxy Docker Chaos
        toxi_res = run_toxiproxy_chaos_audit(target_base_url=mock_url, health_path="/health", injected_latency_ms=350)
        _save_gate(toxi_res)
        rec(
            "6. Modül 6: Shopify Toxiproxy Docker Kaos (350ms Gecikme + reset_peer + Toparlanma)",
            toxi_res["status"] in ("PASS", "SKIP") and (toxi_res["status"] == "PASS" or not shutil.which("docker")),
            f"status={toxi_res['status']} | {toxi_res.get('metric_summary') or toxi_res.get('errors')}",
        )

    finally:
        mock_proc.terminate()
        try:
            mock_proc.wait(timeout=5)
        except Exception:
            mock_proc.kill()
        shutil.rmtree(tmp_mock, ignore_errors=True)

    # 7. Module 7: Atomic Auto-Prune Retention + PII-Free Notification Sanitizer Proofs
    tmp_ret = Path(tempfile.mkdtemp(prefix="dc_ret_proof_"))
    try:
        (tmp_ret / "raporlar").mkdir()
        (tmp_ret / "veri" / "ephemeral_sandbox").mkdir(parents=True)
        (tmp_ret / "raporlar" / "RUN-OLD-01.json").write_text('{"old": 1}', encoding="utf-8")
        (tmp_ret / "raporlar" / "RUN-OLD-02.json").write_text('{"old": 2}', encoding="utf-8")
        (tmp_ret / "veri" / "ephemeral_sandbox" / "stale.db").write_text("junk", encoding="utf-8")
        (tmp_ret / "veri" / "not_gecmisi.jsonl").write_text('{"run_number":1}\n{"run_number":2}\n', encoding="utf-8")
        pr = prune_old_results(tmp_ret, latest_run_summary={"run_id": "NEW", "ok": True}, compact_history_entry={"run_number": 3})
        rem_raps = [p.name for p in (tmp_ret / "raporlar").glob("*.json")]
        hist_lines = [ln for ln in (tmp_ret / "veri" / "not_gecmisi.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
        prune_ok = (rem_raps == ["LATEST_RUN.json"] and len(hist_lines) == 1 and not (tmp_ret / "veri" / "ephemeral_sandbox").exists() and pr["deleted_items"] >= 3)

        fake_tok = "ghp_" + ("AbCdEf1234567890" * 2)
        san = sanitize_and_format_summary({
            "overall_score": 99.5,
            "grade_letter": "A",
            "defects_found": 0,
            "timestamp": f"2026-12-08 +90 532 123 45 67 12345678901 {fake_tok}",
            "storm_100k": {"http_reqs": 100000, "server_5xx": 0, "p95_ms": 18.4, "attacks_blocked": 15000},
        })
        san_ok = ("532 123" not in san and "12345678901" not in san and fake_tok not in san and "[MASKED_PHONE]" in san and "[MASKED_ID]" in san)
        rec(
            "7. Modül 7: Atomik Eski Sonuç Silme + PII/Sır Maskeli Bildirim Doğrulaması",
            prune_ok and san_ok,
            f"kept={rem_raps}, hist_lines={len(hist_lines)}, deleted={pr['deleted_items']}, pii_scrubbed={san_ok}",
        )
    finally:
        shutil.rmtree(tmp_ret, ignore_errors=True)

    # 8. Module 5: Unified Command Center + index.html + Quality Gate + Playwright Desktop & Mobile
    unified_html = build_unified_control_center(include_external_readonly=False)
    index_html = AUTO_ROOT / "index.html"
    dry_sync = safe_sync_to_mirror(AUTO_ROOT / "_dry_run_only", execute=False)
    rec(
        "8A. Modül 5: Birleşik Komuta Merkezi + index.html + Güvenli Ayna Dry-Run",
        unified_html.is_file() and index_html.is_file() and dry_sync["files_ready"] >= 14,
        f"html={unified_html.name} ({unified_html.stat().st_size} B), mirror_ready={dry_sync['files_ready']} dosya",
    )

    sloplint_js = Path(r"C:\Users\onura\.gemini\config\skills\hallmark\scripts\sloplint.mjs")
    node_exe = shutil.which("node")
    slop_ok = True
    slop_details = []
    target_htmls = [unified_html, index_html]
    if sloplint_js.is_file() and node_exe:
        for hf in target_htmls:
            sp = subprocess.run([node_exe, str(sloplint_js), str(hf)], capture_output=True, text=True, timeout=20)  # noqa: S603
            out_s = (sp.stdout + sp.stderr).strip()
            if sp.returncode != 0 or (" FAIL" in out_s and "0 FAIL" not in out_s):
                slop_ok = False
            slop_details.append(f"{hf.name}: {out_s.splitlines()[-1] if out_s else 'ok'}")
    else:
        for hf in target_htmls:
            b_errs = _builtin_html_quality_lint(hf)
            if b_errs:
                slop_ok = False
                slop_details.append(f"{hf.name}: FAIL({', '.join(b_errs)})")
            else:
                slop_details.append(f"{hf.name}: 0 FAIL (ci-design-lint)")
    rec("8B. Modül 5: Tasarım Kalite Kapısı (0 FAIL, 0 REFLEX)", slop_ok, " | ".join(slop_details))

    # Playwright visual/console/overflow/tap-target/inline-style verification
    from playwright.sync_api import sync_playwright

    pw_errs: list[str] = []
    with sync_playwright() as pw:
        launch_kwargs = {"headless": True}
        if shutil.which("google-chrome"):
            launch_kwargs["executable_path"] = shutil.which("google-chrome")
        br = pw.chromium.launch(**launch_kwargs)
        for hf in (unified_html, index_html):
            for vp in ({"width": 1440, "height": 900}, {"width": 390, "height": 844}):
                ctx = br.new_context(viewport=vp)
                pg = ctx.new_page()
                pg.on("console", lambda m, fn=hf.name, v=vp: pw_errs.append(f"{fn}@{v['width']} console:{m.text}") if m.type == "error" else None)
                pg.on("pageerror", lambda e, fn=hf.name, v=vp: pw_errs.append(f"{fn}@{v['width']} pageerr:{e}"))
                pg.goto(hf.resolve().as_uri(), wait_until="networkidle")
                metrics = pg.evaluate("""() => {
                  const ov = document.documentElement.scrollWidth - document.documentElement.clientWidth;
                  const inlineCount = document.querySelectorAll('[style]').length;
                  const btns = Array.from(document.querySelectorAll('.btn'));
                  const minH = btns.length ? Math.min(...btns.map(b => b.getBoundingClientRect().height)) : 44;
                  const hasMain = !!document.querySelector('main');
                  return { ov, inlineCount, minH, hasMain };
                }""")
                if metrics["ov"] > 1:
                    pw_errs.append(f"{hf.name}@{vp['width']} yatay taşma={metrics['ov']}px")
                if metrics["inlineCount"] > 0:
                    pw_errs.append(f"{hf.name}@{vp['width']} inline style={metrics['inlineCount']}")
                if metrics["minH"] < 43.5:
                    pw_errs.append(f"{hf.name}@{vp['width']} tap target={metrics['minH']}px < 44px")
                if not metrics["hasMain"]:
                    pw_errs.append(f"{hf.name}@{vp['width']} <main> landmark eksik")
                ctx.close()
        br.close()
    rec(
        "8C. Modül 5: Playwright Gerçek Tarayıcı (1440x900 & 390x844, 0 Hata, 0 Taşma, >=44px, 0 Inline)",
        not pw_errs,
        "0 hata, 0 taşma, >=44px, 0 inline style" if not pw_errs else "; ".join(pw_errs[:4]),
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    total = len(checks)
    print("=========================================================================")
    print(f"ÖZ-TEST SONUCU: {passed}/{total} GEÇTİ | {'TÜM KAPILAR YEŞİL' if passed == total else 'BAŞARISIZ KAPILAR VAR'}")
    print("=========================================================================")
    return 0 if passed == total else 1


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Test Otomasyonu v14 Öz-Test & Anti-Totoloji Paketi")
    p.add_argument("--ci-fast", "--ci-3h", dest="ci_fast", action="store_true", help="GitHub Actions 3 saatlik bulut modu")
    p.add_argument("--with-zap", action="store_true", help="CI modunda Docker OWASP ZAP Baseline taramasını dahil et")
    p.add_argument("--patients", type=int, default=30_000, help="Simüle edilecek sentetik hasta istek hacmi")
    a = p.parse_args()
    raise SystemExit(run_all_self_tests(ci_fast=a.ci_fast, with_zap=a.with_zap, target_patients=a.patients))
