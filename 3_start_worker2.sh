#!/bin/bash
cd "$(dirname "$0")/worker_2"
source ../myenv/bin/activate
echo "[WORKER 2] Connecting to tcp://127.0.0.1:8786  (working dir: worker_2/)"
python -m distributed.cli.dask_worker tcp://127.0.0.1:8786 \
    --nthreads 2 --name worker_2 --no-dashboard --death-timeout 60
