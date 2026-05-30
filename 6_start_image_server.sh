#!/bin/bash
cd "$(dirname "$0")/master"
source ../myenv/bin/activate
echo "[IMAGE SERVER] Starting on http://0.0.0.0:6000 ..."
python3 image_server.py
