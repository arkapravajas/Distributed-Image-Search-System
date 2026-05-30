@echo off
cd /d F:\GDDC
call venv\Scripts\activate.bat
echo [SCHEDULER] Starting on tcp://127.0.0.1:8786  (dashboard: http://127.0.0.1:8787)
python -m distributed.cli.dask_scheduler --host 0.0.0.0 --port 8786
pause
