@echo off
title Descension Register API
cd /d "%~dp0"
echo Starting Descension registration API...
echo Leave this window open. Close it to stop registration.
echo.
python register_api.py
echo.
echo API stopped.
pause
