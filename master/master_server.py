# =============================================================================
# master/master_server.py
# Flask API  –  Master Node
# =============================================================================
"""
Rebuilt from the original F:\GDDC\master_server.py with these fixes:
  ✓ Paths are config-driven (no hardcoded Linux paths)
  ✓ 2 workers (node_0 + node_1) instead of 5
  ✓ Master encodes query → sends embedding to workers (no shared FS needed)
  ✓ Workers are pinned by name to ensure node_0 searches only Worker 1's shard
  ✓ Retry logic for Dask scheduler connection
  ✓ /health endpoint
  ✓ Supports both JSON body and multipart form upload

Endpoints
---------
  POST /search       — upload image file  (multipart/form-data, key="image")
  POST /search_text  — text query         (JSON: {"query": "...", "top_k": 5})
  GET  /health       — cluster status
  GET  /status       — alias for /health (matches original codebase)

Running
-------
  cd F:\GDDC\master
  python master_server.py
"""

import os
import sys
import json
import time
import logging
import tempfile

import torch
from flask import Flask, request, jsonify
from flask_cors import CORS
from dask.distributed import Client as DaskClient, as_completed

# ---------------------------------------------------------------------------
# Make master/ package importable
# ---------------------------------------------------------------------------
_MASTER_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _MASTER_DIR)

import config
from utils import (
    load_clip_model,
    encode_text,
    encode_image_path,
    encode_image_bytes,
    aggregate_results,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="[MASTER] %(asctime)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Flask
# ---------------------------------------------------------------------------
app = Flask(__name__)
CORS(app)   # allow browser / CLI clients cross-origin

# ---------------------------------------------------------------------------
# Globals (set in __main__ block)
# ---------------------------------------------------------------------------
clip_model     = None
clip_processor = None
dask_client: DaskClient | None = None


# ===========================================================================
# Helper: distribute a pre-computed embedding to all Dask workers
# ===========================================================================

def _fan_out(embedding: list, top_k: int) -> list:
    """
    Submit search_worker(embedding, top_k) to EVERY connected Dask worker
    in parallel, collect results, and return the aggregated top-K list.

    The function submitted to workers imports worker_task from the CWD of
    each worker process (worker_1/ or worker_2/).  Dask serialises only the
    task function + arguments — no large objects are shared via filesystem.
    """
    workers_info = dask_client.scheduler_info().get("workers", {})
    if not workers_info:
        raise RuntimeError("No Dask workers are connected to the scheduler.")

    worker_addresses = list(workers_info.keys())
    log.info(f"Fan-out to {len(worker_addresses)} worker(s)")

    # ------------------------------------------------------------------
    # Task function submitted to each worker
    # This is defined inline so Dask cloudpickle-serialises it cleanly.
    # ------------------------------------------------------------------
    def _remote(emb: list, k: int) -> list:
        try:
            import importlib.util, sys, os
            try:
                import worker_task          # type: ignore
            except ModuleNotFoundError:
                spec = importlib.util.spec_from_file_location(
                    "worker_task",
                    os.path.join(os.getcwd(), "worker_task.py"),
                )
                if spec is None:
                    raise ImportError("worker_task.py not found in worker CWD")
                worker_task = importlib.util.module_from_spec(spec)   # type: ignore
                spec.loader.exec_module(worker_task)                   # type: ignore
                sys.modules["worker_task"] = worker_task

            return worker_task.search_worker(emb, k)
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            print(f"WORKER ERROR:\n{tb}")
            raise RuntimeError(f"TRACEBACK:\n{tb}")

    # Submit one future per worker, pinned to that specific worker address
    futures = [
        dask_client.submit(
            _remote,
            embedding,
            top_k,
            workers=[addr],
            allow_other_workers=False,
            pure=False,   # always re-execute, don't cache
        )
        for addr in worker_addresses
    ]

    # Collect as results arrive
    raw_results = []
    for future, result in as_completed(futures, with_results=True, raise_errors=False):
        if future.status == "error":
            log.error(f"Worker task failed: {future.exception()}")
        else:
            log.info(f"Worker returned {len(result)} hits")
            raw_results.append(result)

    return raw_results


# ===========================================================================
# Routes
# ===========================================================================

@app.route("/health", methods=["GET"])
@app.route("/status", methods=["GET"])
def health():
    """Cluster health / status endpoint."""
    try:
        info     = dask_client.scheduler_info()
        n_workers = len(info.get("workers", {}))
    except Exception as exc:
        log.warning(f"Cannot contact scheduler: {exc}")
        n_workers = -1

    return jsonify({
        "status":   "ok",
        "workers":  n_workers,
        "top_k":    config.TOP_K,
        "model":    config.MODEL_PATH,
    })


@app.route("/search", methods=["POST"])
def search_image():
    """
    Image similarity search.

    Accepts:
      multipart/form-data:  key="image"  (file upload)   — same as original
      application/json:     {"query_type":"image","query":"/abs/path"}
    """
    t0 = time.perf_counter()

    # ------------------------------------------------------------------
    # 1. Get image bytes
    # ------------------------------------------------------------------
    if "image" in request.files:
        # Multipart upload (original client.py behaviour)
        file_bytes = request.files["image"].read()
        top_k      = int(request.form.get("top_k", config.WORKER_TOP_K))
        log.info(f"Image upload — {len(file_bytes):,} bytes  top_k={top_k}")
        embedding = encode_image_bytes(file_bytes, clip_model, clip_processor)

    else:
        # JSON body with a local file path
        data    = request.get_json(force=True, silent=True) or {}
        top_k   = int(data.get("top_k", config.WORKER_TOP_K))
        path    = data.get("query", "")
        if not path or not os.path.isfile(path):
            return jsonify({"error": f"Image not found: {path}"}), 400
        log.info(f"Image path query: {path}  top_k={top_k}")
        embedding = encode_image_path(path, clip_model, clip_processor)

    # ------------------------------------------------------------------
    # 2. Fan out to workers
    # ------------------------------------------------------------------
    try:
        raw = _fan_out(embedding, top_k)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503

    # ------------------------------------------------------------------
    # 3. Aggregate
    # ------------------------------------------------------------------
    final = aggregate_results(raw, top_k=config.TOP_K)
    elapsed = (time.perf_counter() - t0) * 1000

    log.info(f"[/search] done in {elapsed:.0f} ms  →  {len(final)} results")
    return jsonify(final)


@app.route("/search_text", methods=["POST"])
def search_text():
    """
    Text similarity search.

    Body (JSON): {"query": "red floral dress", "top_k": 5}
    """
    t0   = time.perf_counter()
    data = request.get_json(force=True, silent=True) or {}

    query = data.get("query", "").strip()
    top_k = int(data.get("top_k", config.WORKER_TOP_K))

    if not query:
        return jsonify({"error": "Missing 'query' field"}), 400

    log.info(f"[/search_text] query='{query}'  top_k={top_k}")

    embedding = encode_text(query, clip_model, clip_processor)

    try:
        raw = _fan_out(embedding, top_k)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503

    final   = aggregate_results(raw, top_k=config.TOP_K)
    elapsed = (time.perf_counter() - t0) * 1000

    log.info(f"[/search_text] done in {elapsed:.0f} ms  →  {len(final)} results")
    print(f"\n[MASTER] ✅ Top-{len(final)} results for '{query}':")
    print(json.dumps(
        [{k: v for k, v in r.items() if k != "embedding"} for r in final],
        indent=2
    ))
    return jsonify(final)


# ===========================================================================
# Entry point
# ===========================================================================

if __name__ == "__main__":
    log.info("=" * 60)
    log.info("  MASTER SERVER  starting…")
    log.info("=" * 60)

    # ------------------------------------------------------------------
    # 1. Load fine-tuned CLIP model
    # ------------------------------------------------------------------
    log.info(f"Loading CLIP from: {config.MODEL_PATH}")
    clip_model, clip_processor = load_clip_model(config.MODEL_PATH)

    # ------------------------------------------------------------------
    # 2. Connect to Dask scheduler  (retry up to 10 times)
    # ------------------------------------------------------------------
    max_retries = 10
    for attempt in range(1, max_retries + 1):
        try:
            log.info(
                f"Connecting to Dask scheduler: {config.SCHEDULER_ADDRESS} "
                f"(attempt {attempt}/{max_retries})"
            )
            dask_client = DaskClient(config.SCHEDULER_ADDRESS, timeout=15)
            log.info(f"Dask client connected ✓  →  {dask_client}")
            break
        except Exception as exc:
            log.warning(f"Connection failed: {exc}")
            if attempt < max_retries:
                log.info("Retrying in 3 s…")
                time.sleep(3)
            else:
                log.error("Could not connect to Dask scheduler. Is it running?")
                sys.exit(1)

    # Brief pause so workers register
    time.sleep(2)
    n_workers = len(dask_client.scheduler_info().get("workers", {}))
    log.info(f"Workers currently connected: {n_workers}")
    if n_workers == 0:
        log.warning("No workers yet — start worker_1 and worker_2 before searching!")

    # ------------------------------------------------------------------
    # 3. Start Flask
    # ------------------------------------------------------------------
    log.info(f"Flask listening on http://{config.FLASK_HOST}:{config.FLASK_PORT}")
    log.info("  POST /search        — image search (multipart 'image' key)")
    log.info("  POST /search_text   — text search  (JSON {'query':...})")
    log.info("  GET  /health        — cluster status")
    log.info("=" * 60)
    app.run(host=config.FLASK_HOST, port=config.FLASK_PORT, debug=False)
