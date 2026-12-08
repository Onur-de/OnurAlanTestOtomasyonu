@echo off
chcp 65001 >nul
title DentaCore v14 - 3 Saatlik Otonom 100K+ Hasta Daemon ve Canli Komuta Merkezi
set PYTHONDONTWRITEBYTECODE=1
echo ===============================================================================
echo [DENTACORE v14] 3 SAATLIK (180 DK) 100.000+ HASTA FIRTINASI DAEMON + PANEL (8795)
echo Her 3 saatte bir 100.000+ hasta + Red-Team + Toxiproxy + PG17 testini kosar,
echo eski sonuclari otomatik siler ve sonucu bildirimle iletir.
echo ===============================================================================
start "DentaCore Komuta Merkezi Sunucusu" /min "C:\Users\onura\anaconda3\python.exe" -B -X utf8 "%~dp0motor\dashboard_server.py"
start "" "http://127.0.0.1:8795"
"C:\Users\onura\anaconda3\python.exe" -B -X utf8 "%~dp0motor\adversarial_engine.py" --daemon --interval-min 180 --patients 100000
