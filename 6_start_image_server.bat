@echo off
cd /d F:\GDDC\master
call ..\venv\Scripts\activate.bat
echo [IMAGE SERVER] Starting on http://0.0.0.0:6000 ...
python image_server.py
pause
