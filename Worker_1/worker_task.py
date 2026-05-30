# =============================================================================
# worker_1/worker_task.py
# Dask task function for Worker Node 1
# =============================================================================
"""
This module defines:

    search_worker(query_embedding, top_k)  →  List[Dict]

This function is submitted by the master via Dask. It runs INSIDE the worker
process, searches the local ChromaDB shard, prints results to the worker's
terminal, and returns structured results back to the master.

Key design decisions (based on existing codebase analysis)
----------------------------------------------------------
- ChromaDB collection name = "fashion"  (matches build_db.py and distribute_db.py)
- Shard path = F:\GDDC\Worker 1\node_0\  (208 MB, already populated)
- Model path = F:\GDDC\Worker 1\model\   (fine-tuned CLIP safetensors)
- The master encodes the query → sends the embedding (not the raw text/image)
  so workers do NOT need to run CLIP inference. This saves memory per worker.
- Module-level singletons: ChromaDB client loaded once per worker process.
"""

import os
import sys
import json
import time
import logging

# ---------------------------------------------------------------------------
# Make config importable when Dask launches this worker from worker_1/ dir
# ---------------------------------------------------------------------------
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import config  # worker_1/config.py

# ---------------------------------------------------------------------------
# Logging  — includes WORKER_ID in every line so multi-terminal output
# is easy to distinguish
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format=f"[{config.WORKER_ID}] %(asctime)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# ChromaDB — module-level singleton (initialised once per worker process)
# ---------------------------------------------------------------------------
import chromadb

_collection = None


def _get_collection():
    """
    Lazily open the ChromaDB PersistentClient and return the 'fashion'
    collection.  Subsequent calls return the cached object instantly.
    """
    global _collection
    if _collection is not None:
        return _collection

    persist_dir = config.CHROMA_PERSIST_DIR
    log.info(f"Opening ChromaDB shard at: {persist_dir}")

    if not os.path.isdir(persist_dir):
        raise FileNotFoundError(
            f"[{config.WORKER_ID}] ChromaDB shard NOT found: {persist_dir}\n"
            "Make sure 'Worker 1/node_0/' exists and is populated."
        )

    client      = chromadb.PersistentClient(path=persist_dir)
    _collection = client.get_collection(config.CHROMA_COLLECTION)

    count = _collection.count()
    log.info(f"Collection '{config.CHROMA_COLLECTION}' ready — {count:,} vectors")
    return _collection


# ---------------------------------------------------------------------------
# Main Dask task
# ---------------------------------------------------------------------------

def search_worker(query_embedding: list, top_k: int = 5) -> list:
    """
    Search the local ChromaDB shard with the provided embedding.

    Parameters
    ----------
    query_embedding : list[float]
        L2-normalised CLIP embedding (512-dim) serialised as a plain Python
        list (safe for Dask/msgpack transport).
    top_k : int
        Number of nearest-neighbour results to return from THIS shard.

    Returns
    -------
    list[dict]  — each dict:
        {
          "id":        str,      # ChromaDB document ID (integer string from build_db.py)
          "score":     float,    # cosine distance (lower = more similar)
          "document":  str,      # FashionGen text description stored at index time
          "worker_id": str,      # which worker produced this result
          "image_url": str,      # URL to fetch the image from image_server.py
        }
    """
    t0 = time.perf_counter()
    log.info(f"Search request received — top_k={top_k}, type(query_embedding)={type(query_embedding)}")

    if isinstance(query_embedding, int):
        log.error(f"Received INT instead of list! Value: {query_embedding}")
        return []

    try:
        dim = len(query_embedding)
        log.info(f"Embedding dimension: {dim}")
    except TypeError as e:
        log.error(f"TypeError on len(query_embedding): {e}. Value: {repr(query_embedding)}")
        return []

    collection = _get_chroma_collection_safe()
    if collection is None:
        return []

    n_vectors = collection.count()
    if n_vectors == 0:
        log.warning("Collection is empty — returning []")
        return []

    effective_k = min(top_k, n_vectors)

    # -----------------------------------------------------------------------
    # Query ChromaDB  — cosine distance space
    # -----------------------------------------------------------------------
    results = collection.query(
        query_embeddings=[query_embedding],   # batch of 1 query
        n_results=effective_k,
        include=["distances", "documents"],
    )

    ids       = results["ids"][0]
    distances = results["distances"][0]       # cosine distance ∈ [0, 2]
    documents = results.get("documents", [[""] * len(ids)])[0]

    # -----------------------------------------------------------------------
    # Build structured output
    # -----------------------------------------------------------------------
    # Image server URL pattern:  GET /image/<int:i>
    # The ChromaDB document IDs are the original integer indices ← build_db.py
    image_server_base = os.environ.get("IMAGE_SERVER_BASE_URL", "http://127.0.0.1:6000")

    hits = []
    for img_id, dist, doc in zip(ids, distances, documents):
        hits.append({
            "id":        img_id,
            "score":     round(float(dist), 6),      # lower = better (cosine dist)
            "document":  doc,
            "worker_id": config.WORKER_ID,
            "image_url": f"{image_server_base}/image/{img_id}",
        })

    elapsed_ms = (time.perf_counter() - t0) * 1000

    # -----------------------------------------------------------------------
    # PRINT results in worker terminal  (required by spec)
    # -----------------------------------------------------------------------
    print("\n" + "=" * 60)
    print(f"  WORKER: {config.WORKER_ID.upper()}  |  SHARD: {config.WORKER_NAME}")
    print(f"  Query returned {len(hits)} results in {elapsed_ms:.1f} ms")
    print("=" * 60)
    for rank, hit in enumerate(hits, 1):
        print(f"  #{rank:<3}  score={hit['score']:.4f}  id={hit['id']}")
        doc_preview = (hit['document'] or "")[:80]
        if doc_preview:
            print(f"        desc={doc_preview}")
        print(f"        url={hit['image_url']}")
    print("-" * 60 + "\n")

    log.info(f"Returning {len(hits)} results")
    return hits


def _get_chroma_collection_safe():
    """Wrapper around _get_collection() that catches and logs errors."""
    try:
        return _get_collection()
    except FileNotFoundError as exc:
        log.error(str(exc))
        return None
    except Exception as exc:
        log.error(f"Failed to open ChromaDB collection: {exc}")
        return None


# ---------------------------------------------------------------------------
# Self-test (run directly to verify the worker works without Dask)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import numpy as np
    log.info("=== Worker self-test (no Dask) ===")
    dummy = np.random.randn(512).astype("float32")
    dummy /= np.linalg.norm(dummy)
    results = search_worker(dummy.tolist(), top_k=config.WORKER_TOP_K)
    if results:
        log.info(f"Self-test OK — got {len(results)} results")
        log.info(f"Top result: id={results[0]['id']}  score={results[0]['score']}")
    else:
        log.warning("Self-test returned no results (is the ChromaDB shard populated?)")
