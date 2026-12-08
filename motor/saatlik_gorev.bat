@echo off
chcp 65001 >nul
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
set "ROOT_DIR=%~dp0.."
"C:\Users\onura\anaconda3\python.exe" -B -u -X utf8 "%~dp0adversarial_engine.py" --turns 1 --patients 100000 --sync-mirror > "%ROOT_DIR%\veri\son_3saat_gorev.log" 2>&1
set "RUN_RC=%ERRORLEVEL%"

REM Yerel 100K+ sonucu guvenli sekilde GitHub ve canli Pages'a senkronla (eski sonuclar zaten silindi)
cd /d "%ROOT_DIR%"
git add -A raporlar SON_3SAATLIK_SIMULASYON_RAPORU.md SAATLIK_NOT_VE_EKSIK_DEFTERI.md BIRLESIK_KOMUTA_MERKEZI.html index.html canli_denetim_paneli.html veri/not_gecmisi.jsonl veri/enterprise_gates_history.jsonl veri/unified_data.js veri/dashboard_data.js veri/last_github_radar.json veri/live_llm_redteam_state.json veri/weekly_168h_state.json veri/executed_hashes_168h.json veri/run_counter.json veri/last_notification.txt >> "%ROOT_DIR%\veri\son_3saat_gorev.log" 2>&1
git diff --cached --quiet
if %ERRORLEVEL% NEQ 0 (
    git commit -m "chore(local-3h): 100K+ yerel 3 saatlik simulasyon sonucu (eski sonuclar silindi)" >> "%ROOT_DIR%\veri\son_3saat_gorev.log" 2>&1
    git pull --rebase --autostash origin main >> "%ROOT_DIR%\veri\son_3saat_gorev.log" 2>&1
    git push origin main >> "%ROOT_DIR%\veri\son_3saat_gorev.log" 2>&1
)
exit /b %RUN_RC%
