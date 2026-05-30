#!/bin/bash
cd "$(dirname "$0")/client"
source ../myenv/bin/activate
echo "[CLIENT] Connecting to http://127.0.0.1:5000"
python3 client.py
