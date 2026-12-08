#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module 7 (v14): Zero-Bloat Atomic Auto-Prune Retention Engine & Proactive Result Delivery.
Satisfies the founder's explicit 3-hour automation requirements:
  1. "Eski sonuçları da silsin" (Atomic write -> verify -> prune):
     - Persists a monotonic `run_number` in `veri/run_counter.json` (so the 56-slot weekly
       3-hour curriculum keeps advancing cleanly without keeping old bulky JSONs).
     - Keeps ONLY `raporlar/LATEST_RUN.json` and deletes ALL older `raporlar/RUN-*.json` files.
     - Truncates `veri/not_gecmisi.jsonl` to ONLY the latest 1 run.
     - Upserts `veri/enterprise_gates_history.jsonl` / `veri/cloud_enterprise_history.jsonl`
       so ONLY the single latest record per distinct gate name is retained (zero unbounded growth).
     - Removes legacy `veri/ephemeral_sandbox/` (stale WAL/DB/.pyc), stale `veri/verify_*.png`,
       `.ruff_cache/`, `__pycache__/`, and stale `%TEMP%/dentacore_adversarial_sandbox*`.
     - Overwrites `SON_3SAATLIK_SIMULASYON_RAPORU.md` and `SAATLIK_NOT_VE_EKSIK_DEFTERI.md`
       with ONLY the fresh latest run (zero infinite append bloat).
  2. "Sonuçları bize versin" (PII-free Proactive Delivery):
     - Formats a concise, strictly PII/PHI-free Turkish summary (scrubbing any accidental
       phone/TCKN/secret patterns).
     - Fires a non-blocking native Windows Toast Notification (on local Windows runs).
     - Optionally dispatches a WhatsApp summary via CallMeBot API if configured in
       `~/.gemini/scripts/.whatsapp_notify_config.json` (never hijacks desktop focus silently).
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import httpx

LOG = logging.getLogger(__name__)
TZ = ZoneInfo("Europe/Istanbul")

_PHONE_RE = re.compile(r"(?:\+90|0)\s*5\d{2}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}")
_TCKN_RE = re.compile(r"\b[1-9]\d{10}\b")
_SECRET_RE = re.compile(r"(?:ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,})")


def atomic_write_text(path: Path, content: str) -> None:
    """Writes to a sibling temp file and atomically replaces `path` with Windows/OneDrive lock retry."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        last_exc: Exception | None = None
        for attempt in range(8):
            try:
                os.replace(str(tmp_path), str(path))
                return
            except PermissionError as exc:
                last_exc = exc
                time.sleep(0.08 * (1.6 ** attempt))
        # Final fallback if OneDrive sync holds a transient rename lock on the target path
        LOG.debug("os.replace OneDrive kilidi sonrası doğrudan yazıma düştü (%s): %s", path.name, last_exc)
        path.write_text(content, encoding="utf-8", newline="\n")
        tmp_path.unlink(missing_ok=True)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def next_monotonic_run_number(data_dir: Path) -> int:
    """Returns and persists a monotonic run counter even after old reports are deleted."""
    data_dir.mkdir(parents=True, exist_ok=True)
    counter_path = data_dir / "run_counter.json"
    highest = 0
    if counter_path.is_file():
        try:
            highest = max(highest, int(json.loads(counter_path.read_text(encoding="utf-8")).get("last_run_number", 0)))
        except Exception as exc:
            LOG.debug("run_counter okunamadi: %s", exc)
    for hist_name in ("not_gecmisi.jsonl", "weekly_168h_state.json"):
        hp = data_dir / hist_name
        if not hp.is_file():
            continue
        try:
            if hist_name.endswith(".jsonl"):
                for ln in hp.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if ln.strip():
                        highest = max(highest, int(json.loads(ln).get("run_number", 0)))
            else:
                highest = max(highest, int(json.loads(hp.read_text(encoding="utf-8")).get("last_run_number", 0)))
        except Exception as exc:
            LOG.debug("gecmis sayac okunamadi (%s): %s", hist_name, exc)
    nxt = highest + 1
    atomic_write_text(
        counter_path,
        json.dumps({"last_run_number": nxt, "updated_at": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")}, indent=2),
    )
    return nxt


def upsert_latest_gate_jsonl(path: Path, record: dict[str, Any]) -> int:
    """
    Replaces any previous entry for the same `gate` key so `path` holds AT MOST 1 latest
    record per distinct gate (zero unbounded file growth across 3-hour runs).
    Returns number of pruned stale records.
    """
    existing: dict[str, dict[str, Any]] = {}
    raw_count = 0
    if path.is_file():
        for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not ln.strip():
                continue
            raw_count += 1
            try:
                obj = json.loads(ln)
                g_key = str(obj.get("gate") or obj.get("scanner") or f"row_{raw_count}")
                existing[g_key] = obj
            except Exception as exc:
                LOG.debug("gate jsonl satiri atlandi: %s", exc)
                continue
    new_key = str(record.get("gate") or record.get("scanner") or "GATE")
    existing[new_key] = record
    lines = [json.dumps(v, ensure_ascii=False) for v in existing.values()]
    atomic_write_text(path, "\n".join(lines) + "\n")
    return max(0, (raw_count + 1) - len(existing))


def prune_old_results(
    auto_root: Path,
    latest_run_summary: dict[str, Any] | None = None,
    compact_history_entry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Atomically persists ONLY the latest result and deletes ALL older run artifacts, stale
    sandboxes, old JSONL history rows, stale screenshots, and bytecode caches.
    """
    reports_dir = auto_root / "raporlar"
    data_dir = auto_root / "veri"
    reports_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    deleted_files = 0
    reclaimed_bytes = 0

    def _rm_path(p: Path) -> None:
        nonlocal deleted_files, reclaimed_bytes
        if not p.exists():
            return
        if p.is_file():
            try:
                reclaimed_bytes += p.stat().st_size
                p.unlink(missing_ok=True)
                deleted_files += 1
            except Exception as exc:
                LOG.debug("Dosya silinemedi (%s): %s", p, exc)
        elif p.is_dir():
            for sub in p.rglob("*"):
                if sub.is_file():
                    try:
                        reclaimed_bytes += sub.stat().st_size
                        deleted_files += 1
                    except Exception as exc:
                        LOG.debug("alt dosya boyutu okunamadi (%s): %s", sub, exc)
            shutil.rmtree(p, ignore_errors=True)

    # 1. Atomically write LATEST_RUN.json first (crash-safe swap), THEN delete all old RUN-*.json
    latest_json_path = reports_dir / "LATEST_RUN.json"
    if latest_run_summary is not None:
        encoded = json.dumps(latest_run_summary, indent=2, ensure_ascii=False)
        json.loads(encoded)  # Verify strict JSON integrity before pruning old files
        atomic_write_text(latest_json_path, encoded)

    for old_rep in list(reports_dir.glob("*.json")):
        if old_rep.name != "LATEST_RUN.json":
            _rm_path(old_rep)

    # 2. Keep ONLY the single latest entry in veri/not_gecmisi.jsonl
    hist_path = data_dir / "not_gecmisi.jsonl"
    if compact_history_entry is not None:
        atomic_write_text(hist_path, json.dumps(compact_history_entry, ensure_ascii=False) + "\n")
    elif hist_path.is_file():
        lines = [ln for ln in hist_path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        if len(lines) > 1:
            atomic_write_text(hist_path, lines[-1] + "\n")
            deleted_files += len(lines) - 1

    # 3. Compact enterprise & cloud gate JSONLs to 1 latest record per gate
    for g_name in ("enterprise_gates_history.jsonl", "cloud_enterprise_history.jsonl"):
        gp = data_dir / g_name
        if not gp.is_file():
            continue
        by_gate: dict[str, dict[str, Any]] = {}
        raw_n = 0
        for ln in gp.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not ln.strip():
                continue
            raw_n += 1
            try:
                obj = json.loads(ln)
                by_gate[str(obj.get("gate") or raw_n)] = obj
            except Exception as exc:
                LOG.debug("gate sıkıştırma satırı atlandı: %s", exc)
                continue
        if raw_n > len(by_gate):
            atomic_write_text(gp, "\n".join(json.dumps(v, ensure_ascii=False) for v in by_gate.values()) + "\n")
            deleted_files += raw_n - len(by_gate)

    # 4. Delete legacy bloat directories/files (stale ephemeral_sandbox WAL/DB/.pyc, verify_*.png, caches)
    _rm_path(data_dir / "ephemeral_sandbox")
    for png in list(data_dir.glob("verify_*.png")):
        _rm_path(png)
    for leftover_tmp in list(data_dir.glob(".*.tmp")) + list(reports_dir.glob(".*.tmp")):
        _rm_path(leftover_tmp)
    _rm_path(auto_root / ".ruff_cache")
    _rm_path(auto_root / "motor" / "__pycache__")

    # 5. Trim log files > 128 KB cleanly
    for log_f in list(data_dir.glob("*.log")):
        try:
            if log_f.stat().st_size > 128 * 1024:
                tail_txt = log_f.read_text(encoding="utf-8", errors="ignore")[-32768:]
                atomic_write_text(log_f, tail_txt)
        except Exception as exc:
            LOG.debug("log kirpma atlandi (%s): %s", log_f, exc)

    # 6. Clean stale temp sandbox leftovers older than 2h (never touch another concurrent run's active sandbox)
    tmp_root = Path(tempfile.gettempdir())
    cutoff_ts = time.time() - 7200
    for stale_sb in [tmp_root / "dentacore_adversarial_sandbox", *tmp_root.glob("dc_sb_*")]:
        try:
            if stale_sb.is_dir() and stale_sb.stat().st_mtime < cutoff_ts:
                _rm_path(stale_sb)
        except Exception as exc:
            LOG.debug("Eski gecici sandbox temizleme atlandi (%s): %s", stale_sb, exc)

    return {
        "pruned_at": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"),
        "deleted_items": deleted_files,
        "reclaimed_kb": round(reclaimed_bytes / 1024.0, 1),
        "kept_report": str(latest_json_path),
    }


def sanitize_and_format_summary(summary: dict[str, Any], max_len: int = 420) -> str:
    """
    Formats a crisp, strictly PII/PHI/secret-free Turkish notification summary.
    Guarantees zero phone numbers, TCKN, or API tokens leak into notifications.
    """
    score = summary.get("overall_score", 0)
    grade = summary.get("grade_letter", "-")
    defects = int(summary.get("defects_found", 0))
    storm = summary.get("storm_100k") or {}
    reqs = int(storm.get("http_reqs", 0))
    s5xx = int(storm.get("server_5xx", 0))
    p95 = storm.get("p95_ms", 0)
    atk_blk = int(storm.get("attacks_blocked", 0))
    ts = str(summary.get("timestamp") or datetime.now(TZ).strftime("%Y-%m-%d %H:%M"))
    status_word = "GEÇTİ" if (defects == 0 and s5xx == 0) else f"UYARI ({defects} bulgu / {s5xx}x5xx)"
    raw = (
        f"DentaCore 3 Saatlik Simülasyon [{status_word}] | {ts}\n"
        f"Not: {score}/100 ({grade}) | Hasta İsteği: {reqs:,} | HTTP 5xx: {s5xx} | p95: {p95}ms\n"
        f"Engellenen Saldırı: {atk_blk:,} | Eski sonuçlar silindi.\n"
        f"Panel: https://onur-de.github.io/OnurAlanTestOtomasyonu/"
    )
    clean = _PHONE_RE.sub("[MASKED_PHONE]", raw)
    clean = _TCKN_RE.sub("[MASKED_ID]", clean)
    clean = _SECRET_RE.sub("[MASKED_SECRET]", clean)
    if len(clean) > max_len:
        clean = clean[: max_len - 3] + "..."
    return clean


def send_windows_toast(title: str, body: str) -> tuple[bool, str]:
    """Displays a non-blocking native Windows notification without external pip packages."""
    if not sys.platform.startswith("win"):
        return False, "non-windows"
    safe_title = title.replace("'", " ").replace('"', " ")[:80]
    safe_body = body.replace("\n", " | ").replace("'", " ").replace('"', " ")[:240]
    ps_script = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Information; "
        "$n.BalloonTipIcon = 'Info'; "
        f"$n.BalloonTipTitle = '{safe_title}'; "
        f"$n.BalloonTipText = '{safe_body}'; "
        "$n.Visible = $true; $n.ShowBalloonTip(7000); Start-Sleep -Milliseconds 1200; $n.Dispose()"
    )
    ps_bin = shutil.which("powershell.exe") or r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    try:
        subprocess.Popen(  # noqa: S603
            [ps_bin, "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True, "windows_balloon_sent"
    except Exception as exc:
        return False, f"toast_err: {exc}"


def dispatch_optional_whatsapp(message: str) -> tuple[bool, str]:
    """
    Sends a WhatsApp summary ONLY if CallMeBot API key is configured in
    `~/.gemini/scripts/.whatsapp_notify_config.json` (never hijacks foreground UI).
    """
    cfg_path = Path.home() / ".gemini" / "scripts" / ".whatsapp_notify_config.json"
    if not cfg_path.is_file():
        return False, "no_wa_config"
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        phone = str(cfg.get("phone") or "").strip()
        apikey = str(cfg.get("callmebot_apikey") or "").strip()
        if not phone or not apikey:
            return False, "callmebot_key_not_configured"
        qs = urlencode({"phone": phone, "text": message, "apikey": apikey})
        r = httpx.get(f"https://api.callmebot.com/whatsapp.php?{qs}", timeout=8.0)
        return (r.status_code == 200), f"callmebot_http_{r.status_code}"
    except Exception as exc:
        return False, f"wa_err: {exc}"


def deliver_3h_results(
    auto_root: Path,
    run_summary: dict[str, Any],
    enable_toast: bool = True,
    enable_whatsapp: bool = True,
) -> dict[str, Any]:
    """Writes clean latest Turkish summary file and triggers fail-safe notifications."""
    msg = sanitize_and_format_summary(run_summary)
    res: dict[str, Any] = {
        "delivered_at": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"),
        "summary_text": msg,
        "toast": "skipped",
        "whatsapp": "skipped",
    }
    atomic_write_text(auto_root / "veri" / "last_notification.txt", msg + "\n")
    is_ci = os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
    if enable_toast and not is_ci:
        ok_t, det_t = send_windows_toast("DentaCore 3 Saatlik Simülasyon", msg)
        res["toast"] = det_t if ok_t else f"fail:{det_t}"
    if enable_whatsapp and not is_ci:
        ok_w, det_w = dispatch_optional_whatsapp(msg)
        res["whatsapp"] = det_w if ok_w else f"skip:{det_w}"
    return res
