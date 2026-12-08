#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DentaCore v14 — Canlı Komuta Merkezi & Düşman Simülasyonu Yerel HTTP Sunucusu (127.0.0.1:8795).
Tüm panelleri (`BIRLESIK_KOMUTA_MERKEZI.html`, `canli_denetim_paneli.html`, `index.html`,
`SON_3SAATLIK_SIMULASYON_RAPORU.md`, `veri/*.js`) ve anlık yeniden çalıştırma uç noktasını sunar.
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PY_EXE = Path(r"C:\Users\onura\anaconda3\python.exe")
if not PY_EXE.exists():
    PY_EXE = Path(sys.executable)

_RUN_LOCK = threading.Lock()
_IS_RUNNING = False


def _trigger_run_bg() -> None:
    global _IS_RUNNING
    with _RUN_LOCK:
        if _IS_RUNNING:
            return
        _IS_RUNNING = True
    try:
        subprocess.run(  # noqa: S603
            [str(PY_EXE), "-B", "-X", "utf8", str(HERE / "adversarial_engine.py"), "--turns", "1"],
            cwd=str(ROOT),
            timeout=900,
        )
    finally:
        with _RUN_LOCK:
            _IS_RUNNING = False


STATIC_ROUTES: dict[str, tuple[Path, str]] = {
    "/": (ROOT / "BIRLESIK_KOMUTA_MERKEZI.html", "text/html; charset=utf-8"),
    "/index.html": (ROOT / "index.html", "text/html; charset=utf-8"),
    "/BIRLESIK_KOMUTA_MERKEZI.html": (ROOT / "BIRLESIK_KOMUTA_MERKEZI.html", "text/html; charset=utf-8"),
    "/canli_denetim_paneli.html": (ROOT / "canli_denetim_paneli.html", "text/html; charset=utf-8"),
    "/BU_KLASOR_NE_ISE_YARAR.html": (ROOT / "BU_KLASOR_NE_ISE_YARAR.html", "text/html; charset=utf-8"),
    "/SON_3SAATLIK_SIMULASYON_RAPORU.md": (ROOT / "SON_3SAATLIK_SIMULASYON_RAPORU.md", "text/markdown; charset=utf-8"),
    "/SAATLIK_NOT_VE_EKSIK_DEFTERI.md": (ROOT / "SAATLIK_NOT_VE_EKSIK_DEFTERI.md", "text/markdown; charset=utf-8"),
    "/veri/unified_data.js": (ROOT / "veri" / "unified_data.js", "application/javascript; charset=utf-8"),
    "/veri/dashboard_data.js": (ROOT / "veri" / "dashboard_data.js", "application/javascript; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path == "/api/status":
            self._send(200, json.dumps({"running": _IS_RUNNING, "ok": True}).encode("utf-8"), "application/json")
            return
        target = STATIC_ROUTES.get(clean_path)
        if target and target[0].is_file():
            self._send(200, target[0].read_bytes(), target[1])
            return
        self._send(404, b"Not Found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path == "/api/run-now":
            if _IS_RUNNING:
                self._send(409, json.dumps({"ok": False, "message": "Simülasyon zaten çalışıyor"}).encode("utf-8"), "application/json")
                return
            threading.Thread(target=_trigger_run_bg, daemon=True).start()
            self._send(202, json.dumps({"ok": True, "message": "3 saatlik 100K+ simülasyon başlatıldı"}).encode("utf-8"), "application/json")
            return
        self._send(404, b"Not Found", "text/plain; charset=utf-8")


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 8795), Handler)
    print("DentaCore v14 Komuta Merkezi Sunucusu: http://127.0.0.1:8795")
    srv.serve_forever()
