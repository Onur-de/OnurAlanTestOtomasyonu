@echo off
chcp 65001 >nul
set PYTHONDONTWRITEBYTECODE=1
"C:\Users\onura\anaconda3\python.exe" -B -X utf8 "%~dp0adversarial_engine.py" --turns 1 --patients 100000 > "%~dp0..\veri\son_3saat_gorev.log" 2>&1
