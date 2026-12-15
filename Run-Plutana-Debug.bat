@echo off
setlocal
title Plutana Launcher - Debug Output
cd /d "%~dp0"

echo ============================================================
echo                 PLUTANA LAUNCHER DEBUG
echo ============================================================
echo Folder: %CD%
echo.

if not exist "%~dp0Plutana-Launcher.exe" (
    echo ERROR: Plutana-Launcher.exe was not found beside this BAT file.
    echo Put this BAT in the same folder as the launcher EXE.
    echo.
    pause
    exit /b 1
)

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Continue'; $base=(Get-Location).Path; $exe=Join-Path $base 'Plutana-Launcher.exe'; $log=Join-Path $base 'Plutana-Launcher.log'; $out=Join-Path $base 'Plutana-stdout.txt'; $err=Join-Path $base 'Plutana-stderr.txt'; Remove-Item $log,$out,$err -Force -ErrorAction SilentlyContinue; Write-Host 'Starting launcher...'; try { $p=Start-Process -FilePath $exe -WorkingDirectory $base -PassThru -RedirectStandardOutput $out -RedirectStandardError $err; $seen=0; while(-not $p.HasExited) { if(Test-Path $log) { $lines=@(Get-Content -Path $log -ErrorAction SilentlyContinue); if($lines.Count -gt $seen) { for($i=$seen; $i -lt $lines.Count; $i++) { Write-Host $lines[$i] }; $seen=$lines.Count } }; Start-Sleep -Milliseconds 300; $p.Refresh() }; $p.Refresh(); if(Test-Path $log) { $lines=@(Get-Content -Path $log -ErrorAction SilentlyContinue); if($lines.Count -gt $seen) { for($i=$seen; $i -lt $lines.Count; $i++) { Write-Host $lines[$i] } } }; Write-Host ''; Write-Host ('Launcher process exit code: ' + $p.ExitCode); if(Test-Path $out) { Write-Host ''; Write-Host '========== STANDARD OUTPUT =========='; Get-Content $out }; if(Test-Path $err) { Write-Host ''; Write-Host '========== STANDARD ERROR =========='; Get-Content $err }; if(Test-Path $log) { Write-Host ''; Write-Host ('Full log saved to: ' + $log) } else { Write-Host ''; Write-Host 'WARNING: No launcher log was created.' } } catch { Write-Host ''; Write-Host 'LAUNCHER START ERROR:'; Write-Host ($_ | Out-String); Write-Host ('PowerShell error log: ' + $err) }; Write-Host ''; Read-Host 'Press ENTER to close this debug window'";

echo.
echo The launcher log will stream here while the launcher is running.
echo Close the launcher window to finish collecting output.
echo.
pause
