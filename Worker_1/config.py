# =============================================================================
# worker_1/config.py
# Configuration for Worker Node 1
# ChromaDB shard: F:\GDDC\Worker 1\node_0\   (208 MB — already populated)
# Model:          F:\GDDC\Worker 1\model\    (fine-tuned CLIP — already present)
# =============================================================================

import os

# ---------------------------------------------------------------------------
# Worker identity
# ---------------------------------------------------------------------------
WORKER_ID    = "worker_1"
WORKER_NAME  = "node_0"          # matches the ChromaDB shard directory name

# ---------------------------------------------------------------------------
# Paths — resolved relative to this config file's location
# worker_1/ lives at  F:\GDDC\worker_1\
# But the REAL pre-built ChromaDB is at F:\GDDC\Worker 1\node_0\
# We point to that existing shard so no re-indexing is needed.
# ---------------------------------------------------------------------------
_THIS_DIR    = os.path.dirname(os.path.abspath(__file__))
_GDDC_ROOT   = os.path.dirname(_THIS_DIR)          # F:\GDDC

# Existing populated ChromaDB shard (from distribute_db.py)
CHROMA_PERSIST_DIR = os.path.join(_GDDC_ROOT, "worker_1", "node_0")

# Existing fine-tuned CLIP model for this worker
MODEL_PATH = os.path.join(_GDDC_ROOT, "Worker 1", "model")

# ---------------------------------------------------------------------------
# Dask Scheduler
# ---------------------------------------------------------------------------
SCHEDULER_HOST    = os.environ.get("SCHEDULER_HOST", "127.0.0.1")
SCHEDULER_PORT    = int(os.environ.get("SCHEDULER_PORT", 8786))
SCHEDULER_ADDRESS = f"tcp://{SCHEDULER_HOST}:{SCHEDULER_PORT}"

# ---------------------------------------------------------------------------
# ChromaDB collection name (must match build_db.py → "fashion")
# ---------------------------------------------------------------------------
CHROMA_COLLECTION = "fashion"

# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
WORKER_TOP_K = int(os.environ.get("WORKER_TOP_K", 5))
