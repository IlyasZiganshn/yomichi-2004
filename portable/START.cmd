@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3 start_yomichi.py
goto done
:fallback
python start_yomichi.py
:done
if errorlevel 1 pause
