@echo off
cd /d F:\GDDC\worker_2
call ..\venv\Scripts\activate.bat
echo [WORKER 2] Connecting to tcp://127.0.0.1:8786  (working dir: worker_2\)
python -m distributed.cli.dask_worker tcp://127.0.0.1:8786 ^
    --nthreads 2 --name worker_2 --no-dashboard --death-timeout 60
pause
