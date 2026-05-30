#!/bin/bash
cd "$(dirname "$0")/web_client"
source ../myenv/bin/activate
echo "[WEB UI] Starting on http://0.0.0.0:8080 ..."
python3 web_client.py
