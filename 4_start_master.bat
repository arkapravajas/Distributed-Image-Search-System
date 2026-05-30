@echo off
cd /d F:\GDDC\master
call ..\venv\Scripts\activate.bat

echo.
echo [CHECK] Python version:
python --version

echo.
echo [CHECK] Flask installed?
python -c "import flask; print('  flask', flask.__version__)" 2>nul || echo "  MISSING - run: pip install flask"

echo [CHECK] flask_cors installed?
python -c "import flask_cors; print('  flask_cors OK')" 2>nul || echo "  MISSING - run: pip install flask-cors"

echo [CHECK] transformers installed?
python -c "import transformers; print('  transformers', transformers.__version__)" 2>nul || echo "  MISSING"

echo [CHECK] dask.distributed installed?
python -c "import distributed; print('  distributed', distributed.__version__)" 2>nul || echo "  MISSING"

echo [CHECK] Model folder exists?
python -c "import os; p=r'F:\GDDC\model'; print('  OK:', p) if os.path.isdir(p) else print('  MISSING:', p)"

echo [CHECK] Scheduler reachable?
python -c "import socket; s=socket.create_connection(('127.0.0.1',8786),timeout=3); print('  Scheduler OK'); s.close()" 2>nul || echo "  NOT REACHABLE - start 1_start_scheduler.bat first"

echo.
echo ==========================================
echo  Starting master_server.py ...
echo ==========================================
echo.
python master_server.py
pause
