# =============================================================================
# master/utils.py
# CLIP model utilities for the Master Node
# =============================================================================
"""
Provides:
  load_clip_model()    — load fine-tuned CLIP once, cache globally
  encode_text()        — text → L2-normalised float32 vector
  encode_image_path()  — image file → L2-normalised float32 vector
  encode_image_bytes() — raw bytes → L2-normalised float32 vector
  aggregate_results()  — merge worker results, sort, return top-K

Why the MASTER encodes queries (not workers)
--------------------------------------------
The original codebase had TWO designs:
  (a) master_server.py: master encodes image, saves .pt file, workers load it
      → PROBLEM: requires shared filesystem between master and workers
  (b) query_master.py / worker_task.py (text): each worker encodes the text
      → PROBLEM: each worker loads a CLIP model → wasteful RAM/VRAM

Our solution: master encodes → sends the float embedding list to workers.
Workers only need ChromaDB (no CLIP model needed, saves ~600 MB per worker).
"""

import os
import logging
from typing import List, Dict, Any, Tuple, Optional

import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Global cache — model loaded once per master process
# ---------------------------------------------------------------------------
_model:     Optional[CLIPModel]     = None
_processor: Optional[CLIPProcessor] = None
_device:    str = "cuda" if torch.cuda.is_available() else "cpu"


def load_clip_model(model_path: str) -> Tuple[CLIPModel, CLIPProcessor]:
    """
    Load the fine-tuned CLIP from F:\GDDC\model\ (HuggingFace safetensors format).

    Parameters
    ----------
    model_path : str   absolute path to the model directory (must contain config.json)

    Returns
    -------
    (CLIPModel, CLIPProcessor)  — cached globally after first call
    """
    global _model, _processor

    if _model is not None:
        return _model, _processor

    if not os.path.isdir(model_path):
        raise FileNotFoundError(
            f"Model directory not found: {model_path}\n"
            "Expected F:\\GDDC\\model\\  with config.json + model.safetensors"
        )

    log.info(f"Loading fine-tuned CLIP from: {model_path}")
    log.info(f"Device: {_device}")

    _model     = CLIPModel.from_pretrained(model_path).to(_device)
    _processor = CLIPProcessor.from_pretrained(model_path)
    _model.eval()

    log.info("CLIP model loaded and ready ✓")
    return _model, _processor


def encode_text(text: str,
                model: CLIPModel,
                processor: CLIPProcessor) -> List[float]:
    """
    Encode a text string → L2-normalised 512-dim embedding (as Python list).

    Parameters
    ----------
    text      : str   — free-form text query, e.g. "red floral dress"
    model     : CLIPModel
    processor : CLIPProcessor

    Returns
    -------
    list[float]  — length 512, L2-normalised
    """
    inputs = processor(
        text=[text],
        return_tensors="pt",
        padding=True,
        truncation=True,
    ).to(_device)

    with torch.no_grad():
        features = model.get_text_features(**inputs)

    features = features / features.norm(dim=-1, keepdim=True)
    return features.squeeze(0).cpu().numpy().astype("float32").tolist()


def encode_image_path(image_path: str,
                      model: CLIPModel,
                      processor: CLIPProcessor) -> List[float]:
    """
    Encode an image from a filesystem path → L2-normalised embedding.

    Parameters
    ----------
    image_path : str   — absolute path to a JPEG/PNG query image

    Returns
    -------
    list[float]  — length 512
    """
    image = Image.open(image_path).convert("RGB")
    inputs = processor(images=image, return_tensors="pt").to(_device)

    with torch.no_grad():
        features = model.get_image_features(**inputs)

    features = features / features.norm(dim=-1, keepdim=True)
    return features.squeeze(0).cpu().numpy().astype("float32").tolist()


def encode_image_bytes(raw_bytes: bytes,
                       model: CLIPModel,
                       processor: CLIPProcessor) -> List[float]:
    """
    Encode an image supplied as raw bytes (Flask file upload → .read()).

    Returns
    -------
    list[float]  — length 512
    """
    import io
    image = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    inputs = processor(images=image, return_tensors="pt").to(_device)

    with torch.no_grad():
        features = model.get_image_features(**inputs)

    features = features / features.norm(dim=-1, keepdim=True)
    return features.squeeze(0).cpu().numpy().astype("float32").tolist()


def aggregate_results(worker_results: List[List[Dict]],
                      top_k: int = 10) -> List[Dict]:
    """
    Merge results from all workers and return global top-K.

    Sorting: the original codebase sorted by score ASCENDING (cosine distance,
    lower = more similar).  We preserve that convention.

    Parameters
    ----------
    worker_results : list of per-worker result lists
    top_k          : final number of results to return

    Returns
    -------
    list[dict]  — top_k entries sorted by score ascending (best first)
    """
    all_hits: List[Dict] = []
    for batch in worker_results:
        if isinstance(batch, list):
            all_hits.extend(batch)

    if not all_hits:
        log.warning("aggregate_results: no hits from any worker")
        return []

    # De-duplicate by ID, keep lowest score (most similar)
    seen: Dict[str, Dict] = {}
    for hit in all_hits:
        hit_id   = hit.get("id", "")
        existing = seen.get(hit_id)
        if existing is None or hit["score"] < existing["score"]:
            seen[hit_id] = hit

    sorted_hits = sorted(seen.values(), key=lambda h: h["score"])   # ascending
    log.info(
        f"Aggregation: {len(all_hits)} raw hits → "
        f"{len(sorted_hits)} unique → top {top_k}"
    )
    return sorted_hits[:top_k]
