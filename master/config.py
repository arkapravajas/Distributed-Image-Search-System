# =============================================================================
# master/config.py
# Central configuration for the Master Node
# All paths are relative to F:\GDDC\ — the project root
# =============================================================================

import os

# ---------------------------------------------------------------------------
# Project root  (F:\GDDC)
# Resolved from this file's location so it works regardless of working dir.
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# Fine-tuned CLIP model
# The model lives in F:\GDDC\model\ — confirmed present (605 MB safetensors)
# Workers have their own copies in Worker 1\model\ and Worker 2\model\
# Master always loads from PROJECT_ROOT\model\
# ---------------------------------------------------------------------------
MODEL_PATH = os.path.join(PROJECT_ROOT, "master", "model")

# ---------------------------------------------------------------------------
# Dask Scheduler
# Change SCHEDULER_HOST to the master machine's IP for multi-machine mode.
# ---------------------------------------------------------------------------
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "127.0.0.1")
SCHEDULER_PORT = int(os.environ.get("SCHEDULER_PORT", 8786))
SCHEDULER_ADDRESS = f"tcp://{SCHEDULER_HOST}:{SCHEDULER_PORT}"

# ---------------------------------------------------------------------------
# Flask API (master_server.py)
# ---------------------------------------------------------------------------
FLASK_HOST = "0.0.0.0"
FLASK_PORT = int(os.environ.get("FLASK_PORT", 5000))

# ---------------------------------------------------------------------------
# Image server (image_server.py)
# Serves FashionGen images directly from the H5 file by integer index.
# ---------------------------------------------------------------------------
IMAGE_SERVER_PORT = int(os.environ.get("IMAGE_SERVER_PORT", 6000))

# Path to FashionGen H5 file — used by image_server.py
H5_PATH = os.path.join(PROJECT_ROOT, "archive", "fashiongen_256_256_train.h5")

# ---------------------------------------------------------------------------
# ChromaDB — collection name must match what was used in build_db.py
# The original scripts used "fashion" as the collection name.
# ---------------------------------------------------------------------------
CHROMA_COLLECTION = "fashion"

# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
TOP_K          = int(os.environ.get("TOP_K", 10))       # final results to client
WORKER_TOP_K   = int(os.environ.get("WORKER_TOP_K", 5)) # results per worker

# ---------------------------------------------------------------------------
# Worker node paths (used when forming image URLs for the client)
# ---------------------------------------------------------------------------
# Base URL for the image server — update if running on a different host
IMAGE_SERVER_BASE_URL = os.environ.get(
    "IMAGE_SERVER_BASE_URL", f"http://127.0.0.1:{IMAGE_SERVER_PORT}"
)
