@echo off
cd /d F:\GDDC\client
call ..\venv\Scripts\activate.bat
echo [CLIENT] Connecting to http://127.0.0.1:5000
python client.py
pause
