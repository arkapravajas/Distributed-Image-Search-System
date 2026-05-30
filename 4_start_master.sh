#!/bin/bash
cd "$(dirname "$0")/master"
source ../myenv/bin/activate

echo ""
echo "[CHECK] Python version:"
python3 --version

echo ""
echo "[CHECK] Flask installed?"
python3 -c "import flask; print('  flask', flask.__version__)" 2>/dev/null || echo "  MISSING - run: pip install flask"

echo "[CHECK] flask_cors installed?"
python3 -c "import flask_cors; print('  flask_cors OK')" 2>/dev/null || echo "  MISSING - run: pip install flask-cors"

echo "[CHECK] transformers installed?"
python3 -c "import transformers; print('  transformers', transformers.__version__)" 2>/dev/null || echo "  MISSING"

echo "[CHECK] dask.distributed installed?"
python3 -c "import distributed; print('  distributed', distributed.__version__)" 2>/dev/null || echo "  MISSING"

echo "[CHECK] Scheduler reachable?"
python3 -c "import socket; s=socket.create_connection(('127.0.0.1',8786),timeout=3); print('  Scheduler OK'); s.close()" 2>/dev/null || echo "  NOT REACHABLE - start 1_start_scheduler.sh first"

echo ""
echo "=========================================="
echo " Starting master_server.py ..."
echo "=========================================="
echo ""
python3 master_server.py
