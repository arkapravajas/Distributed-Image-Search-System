# =============================================================================
# worker_2/worker_task.py
# Dask task function for Worker Node 2
# =============================================================================
"""
Identical in logic to worker_1/worker_task.py.
Differences are config-driven (WORKER_ID="worker_2", shard=node_1/).

See worker_1/worker_task.py for full documentation.
"""

import os
import sys
import time
import logging

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import config  # worker_2/config.py

logging.basicConfig(
    level=logging.INFO,
    format=f"[{config.WORKER_ID}] %(asctime)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

import chromadb

_collection = None


def _get_collection():
    global _collection
    if _collection is not None:
        return _collection

    persist_dir = config.CHROMA_PERSIST_DIR
    log.info(f"Opening ChromaDB shard at: {persist_dir}")

    if not os.path.isdir(persist_dir):
        raise FileNotFoundError(
            f"[{config.WORKER_ID}] ChromaDB shard NOT found: {persist_dir}\n"
            "Make sure 'worker_2/node_1/' exists and is populated."
        )

    client      = chromadb.PersistentClient(path=persist_dir)
    _collection = client.get_collection(config.CHROMA_COLLECTION)

    count = _collection.count()
    log.info(f"Collection '{config.CHROMA_COLLECTION}' ready -- {count:,} vectors")
    return _collection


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


def search_worker(query_embedding: list, top_k: int = 5) -> list:
    """
    Search this worker's local ChromaDB shard (node_1) with the given embedding.

    Parameters
    ----------
    query_embedding : list[float]   L2-normalised 512-dim CLIP embedding
    top_k           : int           results to return from this shard

    Returns
    -------
    list[dict]  {id, score, document, worker_id, image_url}
    """
    t0 = time.perf_counter()
    log.info(f"Search request received -- top_k={top_k}, type(query_embedding)={type(query_embedding)}")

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
        log.warning("Collection is empty -- returning []")
        return []

    effective_k = min(top_k, n_vectors)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=effective_k,
        include=["distances", "documents"],
    )

    ids       = results["ids"][0]
    distances = results["distances"][0]
    documents = results.get("documents", [[""] * len(ids)])[0]

    image_server_base = os.environ.get("IMAGE_SERVER_BASE_URL", "http://127.0.0.1:6000")

    hits = []
    for img_id, dist, doc in zip(ids, distances, documents):
        hits.append({
            "id":        img_id,
            "score":     round(float(dist), 6),
            "document":  doc,
            "worker_id": config.WORKER_ID,
            "image_url": f"{image_server_base}/image/{img_id}",
        })

    elapsed_ms = (time.perf_counter() - t0) * 1000

    # Print results in worker terminal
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


if __name__ == "__main__":
    import numpy as np
    log.info("=== Worker self-test (no Dask) ===")
    dummy = np.random.randn(512).astype("float32")
    dummy /= np.linalg.norm(dummy)
    results = search_worker(dummy.tolist(), top_k=config.WORKER_TOP_K)
    if results:
        log.info(f"Self-test OK -- got {len(results)} results")
        log.info(f"Top result: id={results[0]['id']}  score={results[0]['score']}")
    else:
        log.warning("Self-test returned no results (is the ChromaDB shard populated?)")
