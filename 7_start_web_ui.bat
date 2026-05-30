@echo off
cd /d F:\GDDC\web_client
call ..\venv\Scripts\activate.bat
echo [WEB UI] Starting on http://0.0.0.0:8080 ...
python web_client.py
pause
