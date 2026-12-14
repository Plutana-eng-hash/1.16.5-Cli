@echo off
setlocal
cd /d "%~dp0"
title Plutana Client 1.16.5 Builder
echo.
echo  ===========================================
echo       PLUTANA CLIENT 1.16.5 - BUILD
echo  ===========================================
echo.
where java >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Java is not installed or not on PATH.
  echo Install a Java 8 JDK, then reopen this window.
  pause
  exit /b 1
)
where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python 3 is not installed or not on PATH.
  echo Install Python 3 and select "Add Python to PATH".
  pause
  exit /b 1
)
echo [1/3] Compiling Plutana client mod...
call gradlew.bat --no-daemon --stacktrace clean build copyClientJar
if errorlevel 1 goto failed
echo.
echo [2/3] Downloading and verifying Minecraft 1.16.5...
if not exist dist mkdir dist
python tools\build_client.py --output dist\vanilla-1.16.5.jar --metadata-output dist\1.16.5-base.json
if errorlevel 1 goto failed
echo.
echo [3/3] Creating version JSON and install ZIP...
python tools\package_modified_client.py --mod-jar build\client\PlutanaClient-1.16.5.jar --vanilla-jar dist\vanilla-1.16.5.jar --metadata dist\1.16.5-base.json --output-dir dist --fabric-loader-version 0.14.25 --fabric-api-version "0.42.0+1.16"
if errorlevel 1 goto failed
echo.
echo [SUCCESS] Build finished.
echo Output: dist\PlutanaClient-1.16.5.zip
explorer dist
pause
exit /b 0
:failed
echo.
echo [FAILED] Build stopped. Read the error above.
pause
exit /b 1
