#!/bin/bash
cd "$(dirname "$0")"
source myenv/bin/activate
echo "[SCHEDULER] Starting on tcp://0.0.0.0:8786"
python -m distributed.cli.dask_scheduler --host 0.0.0.0 --port 8786
