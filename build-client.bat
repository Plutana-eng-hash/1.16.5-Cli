@echo off
setlocal
cd /d "%~dp0"
set "ROOT=%CD%"
set "MCP_DIR=%ROOT%\build\MCP-Reborn"
set "OUT=%ROOT%\dist"
title Plutana Standalone Minecraft 1.16.5 Builder
echo.
echo  ================================================
echo       PLUTANA - STANDALONE MINECRAFT 1.16.5
echo  ================================================
echo.
where java >nul 2>nul || goto nojava
where python >nul 2>nul || goto nopython
where git >nul 2>nul || goto nogit
if exist "%MCP_DIR%" rmdir /s /q "%MCP_DIR%"
if exist "%OUT%" rmdir /s /q "%OUT%"
mkdir "%OUT%"
echo [1/5] Downloading the 1.16.5 source build environment...
git clone --depth 1 --branch 1.16 https://github.com/Hexeption/MCP-Reborn.git "%MCP_DIR%"
if errorlevel 1 goto failed
echo.
echo [2/5] Decompiling Minecraft 1.16.5...
cd /d "%MCP_DIR%"
call gradlew.bat --no-daemon --stacktrace setup
if errorlevel 1 goto failed
if not exist "src\main\java\net\minecraft\client\Minecraft.java" goto failed
echo.
echo [3/5] Applying Plutana changes to the actual Minecraft source...
cd /d "%ROOT%"
python tools\patch_minecraft_source.py "%MCP_DIR%\src\main\java"
if errorlevel 1 goto failed
echo.
echo [4/5] Rebuilding the standalone Minecraft client...
cd /d "%MCP_DIR%"
call gradlew.bat --no-daemon --stacktrace clean build installClient -PversionName=Plutana-1.16.5 -PmcDir="%OUT%\game"
if errorlevel 1 goto failed
if not exist "%OUT%\game\versions\Plutana-1.16.5\Plutana-1.16.5.jar" goto failed
if not exist "%OUT%\game\versions\Plutana-1.16.5\Plutana-1.16.5.json" goto failed
echo.
echo [5/5] Copying only the client JAR and JSON...
copy /y "%OUT%\game\versions\Plutana-1.16.5\Plutana-1.16.5.jar" "%OUT%\Plutana-1.16.5.jar" >nul
copy /y "%OUT%\game\versions\Plutana-1.16.5\Plutana-1.16.5.json" "%OUT%\Plutana-1.16.5.json" >nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Force -LiteralPath '%OUT%\Plutana-1.16.5.jar','%OUT%\Plutana-1.16.5.json' -DestinationPath '%OUT%\Plutana-1.16.5.zip'"
if errorlevel 1 goto failed
echo.
echo [SUCCESS] Standalone client built.
echo Files: dist\Plutana-1.16.5.jar
echo        dist\Plutana-1.16.5.json
echo ZIP:   dist\Plutana-1.16.5.zip
explorer "%OUT%"
pause
exit /b 0

:nojava
echo [ERROR] Install a Java 8 JDK and add java to PATH.
goto failed
:nopython
echo [ERROR] Install Python 3 and add python to PATH.
goto failed
:nogit
echo [ERROR] Install Git for Windows and add git to PATH.
goto failed
:failed
echo.
echo [FAILED] Build stopped. Read the error above.
pause
exit /b 1
