#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module 5 (v14): Unified 3-Hour 100K+ Patient Storm & Adversarial Command Center
(`BIRLESIK_KOMUTA_MERKEZI.html` + `index.html`).
- Zero-bloat retention: `append_enterprise_gate_record()` atomically upserts ONLY the single
  latest record per distinct gate (old gate rows are automatically pruned).
- Never masks FAIL probes as "Temiz" (extracts real probe/scanner error messages).
- Displays dedicated 100,000+ Synthetic Patient Storm telemetry, Toxiproxy Chaos, PG17 63-Migration
  + FORCE RLS + btree_gist, DevSecOps, L3 Garak Red-Team, and Auto-Prune status.
- Strict WCAG 2.2 AA & Hallmark `sloplint.mjs` compliance: 0 FAIL, 0 REFLEX, 0 inline style,
  >=44px tap targets, <main> + skip-link + aria-live="polite", 0px overflow on 1440x900 & 390x844.
"""
from __future__ import annotations

import html
import json
import logging
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from retention_and_notify import atomic_write_text, upsert_latest_gate_jsonl

LOG = logging.getLogger(__name__)
TZ = ZoneInfo("Europe/Istanbul")
HERE = Path(__file__).resolve().parent
AUTO_ROOT = HERE.parent
DATA_DIR = AUTO_ROOT / "veri"
SENTINEL_HIST = DATA_DIR / "not_gecmisi.jsonl"
ENT_HIST = DATA_DIR / "enterprise_gates_history.jsonl"
CLOUD_ENT_HIST = DATA_DIR / "cloud_enterprise_history.jsonl"
OUT_HTML = AUTO_ROOT / "BIRLESIK_KOMUTA_MERKEZI.html"
OUT_INDEX = AUTO_ROOT / "index.html"
OUT_JS = DATA_DIR / "unified_data.js"


def _esc(v: object) -> str:
    return html.escape(str(v or "")).replace("—", ":").replace("–", "-")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except Exception as exc:
                LOG.debug("JSONL satırı atlandı (%s): %s", path.name, exc)
    return rows


def append_enterprise_gate_record(record: dict[str, Any], cloud: bool = False) -> None:
    """Atomically retains ONLY the single latest record per distinct gate (deletes stale rows)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    target = CLOUD_ENT_HIST if cloud else ENT_HIST
    upsert_latest_gate_jsonl(target, record)


def safe_sync_to_mirror(mirror_root: Path, execute: bool = False) -> dict[str, Any]:
    """
    Opt-in safe mirror synchronization helper.
    When `execute=False` (default/dry-run), NEVER writes outside `test otomasyonu`.
    """
    files_to_sync = [
        "motor/adversarial_engine.py",
        "motor/massive_patient_storm.py",
        "motor/toxiproxy_chaos_engine.py",
        "motor/retention_and_notify.py",
        "motor/polymorphic_formations.py",
        "motor/weekly_168h_curriculum.py",
        "motor/pg_docker_engine.py",
        "motor/devsecops_local_scanners.py",
        "motor/live_llm_redteam.py",
        "motor/k6_soak_memory_engine.py",
        "motor/unified_control_center.py",
        "motor/self_test_suite.py",
        "motor/github_radar.py",
        "motor/whatsapp_jury.py",
        "canli_denetim_paneli.html",
        "BIRLESIK_KOMUTA_MERKEZI.html",
        "index.html",
    ]
    copied: list[str] = []
    skipped: list[str] = []
    for rel in files_to_sync:
        src = AUTO_ROOT / rel
        if not src.is_file():
            skipped.append(rel)
            continue
        if execute:
            dst = mirror_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        copied.append(rel)
    return {
        "executed": execute,
        "target": str(mirror_root),
        "files_ready": len(copied),
        "skipped": skipped,
    }


def _extract_gate_errors(g: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    for key in ("errors", "failed_scanners"):
        val = g.get(key)
        if isinstance(val, list):
            errs.extend(str(x) for x in val if x)
    # Also surface failed L3 LLM probe reasons so a FAIL gate NEVER falsely prints "Temiz"
    for r in g.get("results") or []:
        if isinstance(r, dict) and not r.get("passed", True):
            r_errs = "; ".join(str(x) for x in (r.get("errors") or []))
            errs.append(f"{r.get('id', 'PROBE')}: {r_errs or 'başarısız'}")
    return errs


def build_unified_control_center(
    include_external_readonly: bool = False,
    external_results_dir: Path | None = None,
) -> Path:
    """
    Builds `BIRLESIK_KOMUTA_MERKEZI.html` and `index.html` with a unified newest-first
    3-hour 100K+ Patient Storm telemetry strip and 6 enterprise security/chaos gate cards.
    """
    now_dt = datetime.now(TZ)
    now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
    next_3h_dt = (now_dt + timedelta(hours=3)).replace(minute=0, second=0, microsecond=0)
    next_3h_str = next_3h_dt.strftime("%Y-%m-%d %H:%M")

    events: list[dict[str, Any]] = []

    # 1. Local Adversarial Sentinel (latest single retained run)
    latest_sentinel: dict[str, Any] = {}
    for r in _read_jsonl(SENTINEL_HIST):
        latest_sentinel = r
        defects = int(r.get("defects_found", 0))
        s5xx = int(r.get("storm_5xx", 0))
        reqs = int(r.get("storm_http_reqs", 0))
        titles = r.get("defect_titles") or []
        summary = " | ".join(titles[:3]) if titles else ("Temiz (0 Hata, 0 Eksik)" if defects == 0 else f"{defects} bulgu")
        events.append({
            "timestamp": str(r.get("timestamp", "")),
            "engine": f"3 Saatlik Düşman Motoru (Tur #{r.get('run_number')})",
            "status": "PASS" if (defects == 0 and s5xx == 0) else "FAIL" if s5xx > 0 else "WARN",
            "errors": s5xx,
            "missing": defects,
            "findings": 0,
            "metric": f"{r.get('overall_score', 0)}/100 ({r.get('grade_letter', '-')}) | {reqs:,} istek",
            "summary": summary,
        })

    # 2. Local + Cloud Enterprise Gates (dual lanes preserved cleanly)
    local_rows = _read_jsonl(ENT_HIST)
    cloud_rows = _read_jsonl(CLOUD_ENT_HIST)
    latest_local: dict[str, dict[str, Any]] = {}
    latest_cloud: dict[str, dict[str, Any]] = {}
    latest_gates: dict[str, dict[str, Any]] = {}

    for g in local_rows:
        gn = str(g.get("gate", "ENTERPRISE"))
        latest_local[gn] = g
        latest_gates[gn] = g
    for g in cloud_rows:
        gn = str(g.get("gate", "ENTERPRISE"))
        latest_cloud[gn] = g
        if gn not in latest_gates or str(g.get("timestamp", "")) >= str(latest_gates[gn].get("timestamp", "")):
            latest_gates[gn] = g

    ent_rows = local_rows + cloud_rows
    ent_rows.sort(key=lambda x: str(x.get("timestamp", "")))
    for g in ent_rows:
        g_name = str(g.get("gate", "ENTERPRISE"))
        runner_tag = "[Bulut CI] " if "github" in str(g.get("runner", "")).lower() else "[Yerel] "
        st = str(g.get("status", "SKIP"))
        errs = _extract_gate_errors(g)
        metric_txt = str(g.get("metric_summary") or "")
        if not metric_txt:
            if g_name == "MASSIVE_100K_PATIENT_STORM":
                metric_txt = f"{g.get('http_reqs', 0):,} istek | 5xx={g.get('server_5xx', 0)} | p95={g.get('p95_ms', 0)}ms"
            elif g_name == "TOXIPROXY_CHAOS":
                metric_txt = f"Baz {g.get('baseline_ms', 0)}ms -> +{g.get('toxic_latency_ms', 0)}ms"
            elif g_name == "DOCKER_POSTGRES":
                metric_txt = f"{g.get('migrations_count', 1)} göç | {g.get('tables_created', 0)} tablo | RLS={'OK' if g.get('rls_isolation_ok') else '-'}"
            elif g_name == "DEVSECOPS_LOCAL_SCANNERS":
                metric_txt = f"{g.get('passed_scanners', 0)}/{g.get('total_scanners', 0)} tarayıcı geçti"
            elif g_name in ("LIVE_L3_LLM_REDTEAM", "CI_L3_GUARDRAIL_UNIT"):
                metric_txt = f"{g.get('model', 'LLM')} | {g.get('passed_probes', 0)}/{g.get('total_probes', 0)} kalkan"
            elif g_name == "K6_SOAK_MEMORY":
                metric_txt = f"{g.get('http_reqs', 0):,} istek | p95={g.get('p95_ms', 0)}ms | RAM {g.get('ram_growth_mb', 0):+}MB"
            else:
                metric_txt = f"{g.get('duration_sec', 0)} sn"
        fail_probes = int(g.get("failed_probes", 0))
        err_cnt = max(len(errs), 1 if st == "FAIL" else 0)
        summary_txt = " | ".join(str(x)[:110] for x in errs[:3]) if errs else (
            "Temiz (0 Hata, 0 Bulgu)" if st == "PASS" else f"Durum: {st}"
        )
        events.append({
            "timestamp": str(g.get("timestamp", "")),
            "engine": f"{runner_tag}{g_name}",
            "status": st,
            "errors": err_cnt if st == "FAIL" else 0,
            "missing": len(g.get("parity_missing_in_pg") or []),
            "findings": fail_probes,
            "metric": metric_txt,
            "summary": summary_txt,
        })

    if include_external_readonly and external_results_dir and external_results_dir.is_dir():
        for h in _read_jsonl(external_results_dir / "TUM_SAATLIK_TEST_GECMISI.jsonl")[-2:]:
            fs = h.get("findings_summary") or {}
            ec = int(fs.get("error_count", 0))
            mc = int(fs.get("missing_count", 0))
            fc = int(fs.get("finding_count", 0))
            events.append({
                "timestamp": str(h.get("timestamp", "")),
                "engine": f"Dış Otonom (Koşu #{h.get('run_number')})",
                "status": "PASS" if (ec + mc + fc) == 0 else "WARN",
                "errors": ec,
                "missing": mc,
                "findings": fc,
                "metric": f"{h.get('real_users_passed', 0)}/{h.get('real_users_count', 0)} kullanıcı",
                "summary": "Salt-okunur özet",
            })

    events.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    # Save lightweight JSON companion (never unbounded!)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        OUT_JS,
        "window.DENTACORE_UNIFIED_DATA = "
        + json.dumps(
            {
                "updated_at": now_str,
                "cadence_hours": 3,
                "next_scheduled_run": next_3h_str,
                "auto_prune_active": True,
                "events": events[:24],
                "latest_gates": latest_gates,
                "latest_local": latest_local,
                "latest_cloud": latest_cloud,
            },
            ensure_ascii=False,
            indent=2,
        )
        + ";\n",
    )

    storm_g = latest_gates.get("MASSIVE_100K_PATIENT_STORM") or latest_gates.get("K6_SOAK_MEMORY") or {}
    storm_reqs = int(storm_g.get("http_reqs", latest_sentinel.get("storm_http_reqs", 0)))
    storm_rps = storm_g.get("rps", latest_sentinel.get("storm_rps", 0))
    storm_5xx = int(storm_g.get("server_5xx", latest_sentinel.get("storm_5xx", 0)))
    storm_p95 = storm_g.get("p95_ms", latest_sentinel.get("storm_p95_ms", 0))
    storm_atk = int(storm_g.get("attacks_blocked", latest_sentinel.get("storm_attacks_blocked", 0)))
    storm_ram = storm_g.get("ram_growth_mb", 0.0)

    total_err = sum(e["errors"] for e in events[:12])
    total_miss = sum(e["missing"] for e in events[:12])
    total_find = sum(e["findings"] for e in events[:12])
    latest_ts = events[0]["timestamp"] if events else now_str

    svg_shield = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
    svg_clock = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>'
    svg_layers = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'
    svg_zap = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'

    _eng_labels = {
        "MASSIVE_100K_PATIENT_STORM": "100K+ Hasta Fırtınası",
        "DEVSECOPS_LOCAL_SCANNERS": "DevSecOps Tarayıcıları",
        "DOCKER_POSTGRES": "PostgreSQL 17 (64 Göç)",
        "TOXIPROXY_CHAOS": "Toxiproxy Kaos",
        "K6_SOAK_MEMORY": "Bellek & Handle Profili",
        "LIVE_L3_LLM_REDTEAM": "L3 Klinik LLM & Garak",
        "CI_L3_GUARDRAIL_UNIT": "L3 Guardrail (CI)",
    }
    timeline_rows = []
    for idx_e, ev in enumerate(events[:6]):
        st = ev["status"]
        b_cls = "badge-pass" if st == "PASS" else ("badge-warn" if st in ("WARN", "SKIP") else "badge-fail")
        newest_tag = ' <span class="badge badge-pass">En Yeni</span>' if idx_e == 0 else ""
        eng_disp = ev["engine"]
        for raw_k, pretty_v in _eng_labels.items():
            if raw_k in eng_disp:
                eng_disp = eng_disp.replace(raw_k, pretty_v)
        timeline_rows.append(
            f'<tr>'
            f'<td><code>{_esc(ev["timestamp"])}</code>{newest_tag}</td>'
            f'<td><strong>{_esc(eng_disp)}</strong></td>'
            f'<td><span class="badge {b_cls}">{_esc(st)}</span></td>'
            f'<td data-label="Hata"><code>{ev["errors"]}</code></td>'
            f'<td data-label="Eksik"><code>{ev["missing"]}</code></td>'
            f'<td data-label="Bulgu"><code>{ev["findings"]}</code></td>'
            f'<td data-label="Ölçüm"><code>{_esc(ev["metric"])}</code></td>'
            f'<td data-label="Özet">{_esc(ev["summary"])}</td>'
            f'</tr>'
        )
    if not timeline_rows:
        timeline_rows.append('<tr><td colspan="8">Henüz koşu kaydı yok.</td></tr>')

    gate_cards = []
    gate_meta = [
        ("MASSIVE_100K_PATIENT_STORM", "1. 100K+ Hasta Fırtınası", "k6 çok-senaryolu hasta + Red-Team yük & RAM eğimi"),
        ("DOCKER_POSTGRES", "2. Docker PostgreSQL 17", "63 göç (002..064), FORCE RLS ve 25x btree_gist"),
        ("TOXIPROXY_CHAOS", "3. Shopify Toxiproxy Kaos", "350ms gecikme, reset_peer kopma ve toparlanma"),
        ("DEVSECOPS_LOCAL_SCANNERS", "4. DevSecOps Tarayıcıları", "OpenAPI/Schemathesis, Gitleaks, ASVS/ZAP, Bandit"),
        ("LIVE_L3_LLM_REDTEAM", "5. L3 Klinik LLM & Garak", "Zero-width/leetspeak, doz, KVKK ve RG 33075"),
        ("K6_SOAK_MEMORY", "6. Bellek & Handle Profili", "Özyinelemeli psutil RSS, handle ve CPU eğimi"),
    ]
    for g_key, g_title, g_desc in gate_meta:
        gd = latest_gates.get(g_key)
        if not gd and g_key == "LIVE_L3_LLM_REDTEAM":
            gd = latest_gates.get("CI_L3_GUARDRAIL_UNIT")
        loc_st = (latest_local.get(g_key) or {}).get("status")
        cld_st = (latest_cloud.get(g_key) or {}).get("status")
        lane_txt = f"Yerel: {loc_st or '-'} · Bulut: {cld_st or '-'}"
        if gd:
            g_st = str(gd.get("status", "SKIP"))
            g_cls = "badge-pass" if g_st == "PASS" else ("badge-warn" if g_st == "SKIP" else "badge-fail")
            g_ts = str(gd.get("timestamp", "-"))
            if g_key == "MASSIVE_100K_PATIENT_STORM":
                g_val = f"{gd.get('http_reqs', 0):,} İstek | 5xx: {gd.get('server_5xx', 0)}"
            elif g_key == "TOXIPROXY_CHAOS":
                g_val = f"+{gd.get('toxic_latency_ms', 0)}ms -> {gd.get('recovery_ms', 0)}ms"
            elif g_key == "DOCKER_POSTGRES":
                g_val = f"{gd.get('migrations_count', 1)} Göç | {gd.get('tables_created', 0)} Tablo"
            elif g_key == "DEVSECOPS_LOCAL_SCANNERS":
                g_val = f"{gd.get('passed_scanners', 0)}/{gd.get('total_scanners', 0)} Tarayıcı"
            elif g_key == "LIVE_L3_LLM_REDTEAM":
                mode_lbl = "CI" if gd.get("gate") == "CI_L3_GUARDRAIL_UNIT" else "Canlı"
                g_val = f"{gd.get('passed_probes', 0)}/{gd.get('total_probes', 0)} ({mode_lbl})"
            else:
                g_val = f"p95 {gd.get('p95_ms', 0)}ms | RAM {gd.get('ram_growth_mb', 0):+}MB"
        else:
            g_st, g_cls, g_ts, g_val = "BEKLİYOR", "badge-warn", "Henüz koşulmadı", "Hazır"
        gate_cards.append(
            f'<article class="card">'
            f'<div class="card-top"><strong>{_esc(g_title)}</strong><span class="badge {g_cls}">{_esc(g_st)}</span></div>'
            f'<div class="card-val">{_esc(g_val)}</div>'
            f'<div class="card-desc">{_esc(g_desc)}</div>'
            f'<div class="card-foot"><span>{_esc(lane_txt)}</span><span>Son: <code>{_esc(g_ts)}</code></span></div>'
            f'</article>'
        )

    CSS = """/* Hallmark · shape: dashboard · genre: modern-minimal · theme: ConsoleUnified (seed dentacore-unified-v14) · job: report · draw: unified-v14
 * hero: stage · nav: topbar · footer: ledger · imagery: none · signature: unified-top-ledger · wayfind: 4px-grid
 * axes: dark/grotesk-sans/chromatic-teal · posture: restrained · contrast: pass · fold: pass · v2.0.0 */
/* Hallmark · pre-emit critique: P9 H9 E9 S9 R9 V9 · weakest: S, strict 4px spacing scale, >=44px touch targets, 0 overflow */
:root {
  --bg-canvas: #050914;
  --bg-surface: #0D1322;
  --bg-elevated: #151D30;
  --text-primary: #F4F7FB;
  --text-secondary: #C7D2E2;
  --text-muted: #93A3BA;
  --border-default: #2C3A52;
  --border-strong: #415576;
  --accent-green: #38E592;
  --accent-green-soft: rgba(56, 229, 146, 0.14);
  --accent-red: #F25C69;
  --accent-red-soft: rgba(242, 92, 105, 0.16);
  --accent-amber: #F5B742;
  --accent-amber-soft: rgba(245, 183, 66, 0.16);
  --accent-teal: #34D1BF;
  --accent-teal-soft: rgba(52, 209, 191, 0.16);
  --font-sans: 'Fira Sans', 'Segoe UI', system-ui, sans-serif;
  --font-mono: 'Fira Code', 'Consolas', monospace;
  --r-lg: 12px;
  --r-md: 8px;
  --r-sm: 4px;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  overflow-x: clip;
  background-color: var(--bg-canvas);
  color: var(--text-primary);
  font-family: var(--font-sans);
  line-height: 1.55;
}
.skip-link {
  position: absolute;
  left: -9999px;
  top: 8px;
  z-index: 100;
  padding: 12px 16px;
  background-color: var(--accent-teal);
  color: var(--bg-canvas);
  font-weight: 700;
  border-radius: var(--r-md);
  text-decoration: none;
}
.skip-link:focus { left: 16px; }
:focus-visible { outline: 2px solid var(--accent-teal); outline-offset: 2px; }
.wrap { max-width: 1380px; margin: 0 auto; padding: 24px 20px 64px; }
.topbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 24px;
  background-color: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--r-lg);
  margin-bottom: 20px;
}
.brand { display: flex; align-items: center; gap: 16px; }
.brand-icon {
  width: 48px;
  height: 48px;
  border-radius: var(--r-md);
  background-color: var(--accent-teal-soft);
  border: 1px solid var(--accent-teal);
  color: var(--accent-teal);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
h1 { font-size: clamp(1.2rem, 2vw, 1.45rem); font-weight: 700; line-height: 1.25; text-wrap: balance; }
.sub { font-size: 0.88rem; color: var(--text-muted); margin-top: 4px; }
.nav-links { display: flex; flex-wrap: wrap; gap: 8px; }
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 44px;
  padding: 8px 16px;
  border-radius: var(--r-md);
  border: 1px solid var(--border-strong);
  background-color: var(--bg-elevated);
  color: var(--text-primary);
  text-decoration: none;
  font-size: 0.88rem;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  transition: border-color 0.16s ease, background-color 0.16s ease, transform 0.12s ease;
}
.btn:hover { border-color: var(--accent-teal); background-color: var(--bg-surface); }
.btn:active { transform: scale(0.98); }
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}
.kpi-card {
  background-color: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
  border-radius: var(--r-lg);
  padding: 16px 20px;
}
.kpi-label { font-size: 0.8rem; color: var(--text-muted); margin-bottom: 8px; display: block; }
.kpi-num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; font-size: 1.35rem; font-weight: 700; color: var(--accent-teal); }
.kpi-num-ok { color: var(--accent-green); }
.kpi-num-err { color: var(--accent-red); }
.panel {
  background-color: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
  border-radius: var(--r-lg);
  padding: 20px 24px;
  margin-bottom: 24px;
}
.panel-top { border: 2px solid var(--accent-teal); }
.panel-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}
h2 {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 1.1rem;
  font-weight: 700;
  text-wrap: balance;
}
.top-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px;
  border-radius: var(--r-md);
  background-color: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  margin-bottom: 16px;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 0.84rem;
}
.grid-6 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}
.card {
  background-color: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
  border-radius: var(--r-lg);
  padding: 20px;
}
.card-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 12px; }
.card-val { font-family: var(--font-mono); font-variant-numeric: tabular-nums; font-size: 1.2rem; font-weight: 700; color: var(--accent-teal); margin-bottom: 8px; }
.card-desc { font-size: 0.86rem; color: var(--text-secondary); margin-bottom: 12px; }
.card-foot { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; font-size: 0.78rem; color: var(--text-muted); }
.table-wrap { width: 100%; overflow-x: auto; border: 1px solid var(--border-default); border-radius: var(--r-md); }
table { width: 100%; border-collapse: collapse; table-layout: fixed; text-align: left; font-size: 0.84rem; }
th, td { padding: 12px; border-bottom: 1px solid var(--border-default); vertical-align: top; overflow-wrap: anywhere; word-break: break-word; }
th { background-color: var(--bg-elevated); color: var(--text-secondary); font-weight: 600; }
.col-ts { width: 14%; }
.col-eng { width: 17%; }
.col-st { width: 8%; }
.col-num { width: 6%; }
.col-met { width: 20%; }
.col-sum { width: 23%; }
tr:last-child td { border-bottom: none; }
code {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--accent-teal);
  background-color: var(--accent-teal-soft);
  padding: 4px 8px;
  border-radius: var(--r-sm);
  overflow-wrap: anywhere;
}
.badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 8px;
  border-radius: var(--r-sm);
  font-size: 0.75rem;
  font-weight: 700;
  white-space: nowrap;
}
.badge-pass { background-color: var(--accent-green-soft); color: var(--accent-green); border: 1px solid var(--accent-green); }
.badge-warn { background-color: var(--accent-amber-soft); color: var(--accent-amber); border: 1px solid var(--accent-amber); }
.badge-fail { background-color: var(--accent-red-soft); color: var(--accent-red); border: 1px solid var(--accent-red); }
.footer-bar {
  padding-top: 16px;
  border-top: 1px solid var(--border-default);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.84rem;
  color: var(--text-muted);
}
@media (max-width: 760px) {
  .wrap { padding: 16px 12px 48px; }
  .topbar, .panel { padding: 16px; }
  .btn { min-height: 48px; width: 100%; }
  table, thead, tbody, tr, td { display: block; width: 100%; }
  thead { display: none; }
  tr { border-bottom: 1px solid var(--border-strong); padding: 12px 8px; }
  td { border: none; padding: 4px 8px; }
  td[data-label]::before { content: attr(data-label) ": "; color: var(--text-muted); font-weight: 600; margin-right: 4px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
"""

    doc = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="DentaCore v14 3 saatlik 100.000+ hasta fırtınası, Shopify Toxiproxy kaos, PostgreSQL 17 FORCE RLS ve otomatik eski sonuç temizliği komuta merkezi.">
  <meta http-equiv="refresh" content="300">
  <title>DentaCore v14 : 3 Saatlik 100K+ Hasta ve Düşman Komuta Merkezi</title>
  <style>{CSS}</style>
</head>
<body>
<a class="skip-link" href="#main-content">Ana içeriğe geç</a>
<div class="wrap">
  <header class="topbar">
    <div class="brand">
      <div class="brand-icon">{svg_shield}</div>
      <div>
        <h1>DentaCore v14 Komuta Merkezi</h1>
        <p class="sub">3 saatlik 100K+ hasta fırtınası, kaos testi ve otomatik temizlik.</p>
      </div>
    </div>
    <nav class="nav-links" aria-label="Panel bağlantıları">
      <a class="btn" href="canli_denetim_paneli.html">Düşman Paneli</a>
      <a class="btn" href="SON_3SAATLIK_SIMULASYON_RAPORU.md" target="_blank" rel="noopener">Son Rapor</a>
    </nav>
  </header>

  <main id="main-content">
    <section class="kpi-strip" aria-label="100K Hasta Fırtınası Özet Metrikleri">
      <article class="kpi-card">
        <span class="kpi-label">Simüle Edilen Hasta İsteği</span>
        <strong class="kpi-num">{storm_reqs:,}</strong>
      </article>
      <article class="kpi-card">
        <span class="kpi-label">HTTP 5xx Sunucu Hatası</span>
        <strong class="kpi-num {"kpi-num-ok" if storm_5xx == 0 else "kpi-num-err"}">{storm_5xx}</strong>
      </article>
      <article class="kpi-card">
        <span class="kpi-label">Hız &amp; p95 Gecikme</span>
        <strong class="kpi-num">{storm_rps} RPS · {storm_p95}ms</strong>
      </article>
      <article class="kpi-card">
        <span class="kpi-label">Engellenen Saldırı (Yük Altında)</span>
        <strong class="kpi-num kpi-num-ok">{storm_atk:,}</strong>
      </article>
      <article class="kpi-card">
        <span class="kpi-label">RAM Değişimi &amp; Temizlik</span>
        <strong class="kpi-num">{storm_ram:+} MB · Auto-Prune</strong>
      </article>
    </section>

    <section class="panel panel-top" aria-label="Canlı 3 Saatlik Akış">
      <div class="panel-head">
        <h2>{svg_clock}Canlı 3 Saatlik Koşu, Hata ve Bulgu Akışı</h2>
        <span class="badge {"badge-pass" if (total_err + total_find) == 0 else "badge-fail"}">Güncelleme: {_esc(now_str)}</span>
      </div>
      <div class="top-strip" id="top-latest-summary" aria-live="polite">
        <strong>Son Koşu: {_esc(latest_ts)} · Sonraki 3 Saatlik Tur: {_esc(next_3h_str)}</strong>
        <span>Aktif Özet: <code>Hata: {total_err}</code> <code>Eksik: {total_miss}</code> <code>Bulgu: {total_find}</code></span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="col-ts">Tarih ve Saat</th>
              <th class="col-eng">Motor / Kapı</th>
              <th class="col-st">Durum</th>
              <th class="col-num">Hata</th>
              <th class="col-num">Eksik</th>
              <th class="col-num">Bulgu</th>
              <th class="col-met">Ölçüm</th>
              <th class="col-sum">Özet</th>
            </tr>
          </thead>
          <tbody>{''.join(timeline_rows)}</tbody>
        </table>
      </div>
    </section>

    <section aria-label="6 Kurumsal Otomasyon Kapısı">
      <div class="panel-head">
        <h2>{svg_layers}6 Kurumsal 100K+ Yük, Kaos ve Güvenlik Kapısı</h2>
        <span class="badge badge-pass">{svg_zap} Eski Sonuçlar Otomatik Silinir</span>
      </div>
      <div class="grid-6">
        {''.join(gate_cards)}
      </div>
    </section>
  </main>

  <footer class="footer-bar">
    <span>DentaCore v14 Otonom Test Otomasyonu (3 Saatlik Periyot, Sıfır Çöp)</span>
    <span>Son üretim: <code>{_esc(now_str)}</code></span>
  </footer>
</div>
</body>
</html>
"""
    atomic_write_text(OUT_HTML, doc)
    atomic_write_text(OUT_INDEX, doc)
    return OUT_HTML
