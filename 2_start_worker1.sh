#!/bin/bash
cd "$(dirname "$0")/worker_1"
source ../myenv/bin/activate
echo "[WORKER 1] Connecting to tcp://127.0.0.1:8786  (working dir: worker_1/)"
python -m distributed.cli.dask_worker tcp://127.0.0.1:8786 \
    --nthreads 2 --name worker_1 --no-dashboard --death-timeout 60
