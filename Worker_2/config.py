# =============================================================================
# worker_2/config.py
# Configuration for Worker Node 2
# ChromaDB shard: F:\GDDC\Worker 2\node_1\   (209 MB — already populated)
# Model:          F:\GDDC\Worker 2\model\    (fine-tuned CLIP — already present)
# =============================================================================

import os

# ---------------------------------------------------------------------------
# Worker identity
# ---------------------------------------------------------------------------
WORKER_ID    = "worker_2"
WORKER_NAME  = "node_1"

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_THIS_DIR    = os.path.dirname(os.path.abspath(__file__))
_GDDC_ROOT   = os.path.dirname(_THIS_DIR)

# Existing populated ChromaDB shard
CHROMA_PERSIST_DIR = os.path.join(_GDDC_ROOT, "worker_2", "node_1")

# Existing fine-tuned CLIP model
MODEL_PATH = os.path.join(_GDDC_ROOT, "Worker 2", "model")

# ---------------------------------------------------------------------------
# Dask Scheduler
# ---------------------------------------------------------------------------
SCHEDULER_HOST    = os.environ.get("SCHEDULER_HOST", "127.0.0.1")
SCHEDULER_PORT    = int(os.environ.get("SCHEDULER_PORT", 8786))
SCHEDULER_ADDRESS = f"tcp://{SCHEDULER_HOST}:{SCHEDULER_PORT}"

# ---------------------------------------------------------------------------
# ChromaDB
# ---------------------------------------------------------------------------
CHROMA_COLLECTION = "fashion"

# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
WORKER_TOP_K = int(os.environ.get("WORKER_TOP_K", 5))
