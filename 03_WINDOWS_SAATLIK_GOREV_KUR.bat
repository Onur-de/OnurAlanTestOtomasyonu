@echo off
chcp 65001 >nul
title DentaCore v14 - Windows 3 Saatlik Otomatik Gorev Zamanlayici Kurulumu
echo ===============================================================================
echo Windows Gorev Zamanlayici'ya her 3 SAATTE BIR (sessiz arka plan) calisacak
echo "DentaCore_Saatlik_Dusman_Test_Otomasyonu" (v14 - 3 Saatlik 100K+ Hasta) kaydediliyor...
echo ===============================================================================
powershell -NoProfile -ExecutionPolicy Bypass -Command "$root = '%~dp0'.TrimEnd('\'); $vbs = Join-Path $root 'motor\gizli_3saat_kosucu.vbs'; $act = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument ('//B //Nologo \"' + $vbs + '\"') -WorkingDirectory $root; $trig = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddHours([math]::Ceiling((Get-Date).Hour / 3.0) * 3) -RepetitionInterval (New-TimeSpan -Hours 3); $set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew; Register-ScheduledTask -TaskName 'DentaCore_Saatlik_Dusman_Test_Otomasyonu' -Action $act -Trigger $trig -Settings $set -Description 'DentaCore v14: Her 3 saatte bir 100.000+ sentetik hasta, Toxiproxy kaos, PG17 FORCE RLS ve Red-Team calistirir; eski sonuclari silip bildirim gonderir.' -Force | Out-Null; Write-Host '[OK] 3 saatlik gizli gorev basariyla kaydedildi!'"
pause
