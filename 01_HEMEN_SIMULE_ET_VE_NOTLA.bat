@echo off
chcp 65001 >nul
title DentaCore v14 - Hemen 100.000+ Hasta ve Dusman Simulasyonu Calistir
set PYTHONDONTWRITEBYTECODE=1
echo ===============================================================================
echo [DENTACORE v14 ADVERSARIAL SENTINEL] 100.000+ HASTA + KAOS + RED-TEAM BASLIYOR
echo Hedef: C:\Users\onura\OneDrive\Masaüstü\Gerçek kurumsal otomasyon
echo Politika: Eski sonuclar otomatik silinir, yalniz en guncel rapor kalir.
echo ===============================================================================
"C:\Users\onura\anaconda3\python.exe" -B -X utf8 "%~dp0motor\adversarial_engine.py" --turns 1 --patients 100000
echo.
echo [OK] Sonuc SON_3SAATLIK_SIMULASYON_RAPORU.md ve BIRLESIK_KOMUTA_MERKEZI.html dosyasina islendi!
start "" "%~dp0BIRLESIK_KOMUTA_MERKEZI.html"
pause
