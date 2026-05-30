# =============================================================================
# master/image_server.py
# Serves FashionGen images from the H5 file by integer ID
# =============================================================================
"""
Rebuilt from F:\GDDC\image_server.py with these fixes:
  ✓ H5 path is config-driven (no hardcoded Linux path)
  ✓ Falls back gracefully if H5 file is not present (not blocking master)
  ✓ Port from config  (default 6000, matches original)
  ✓ /health endpoint added
  ✓ CORS enabled

Endpoint
--------
  GET /image/<int:i>   → JPEG image of FashionGen sample i
  GET /total           → {"total": N}  (matches original)
  GET /health          → {"status":"ok", "total": N}

Running
-------
  cd F:\GDDC\master
  python image_server.py
"""

import io
import os
import sys
import logging

from flask import Flask, send_file, jsonify
from flask_cors import CORS
from PIL import Image

# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

logging.basicConfig(
    level=logging.INFO,
    format="[IMG-SERVER] %(asctime)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
app  = Flask(__name__)
CORS(app)

# ---------------------------------------------------------------------------
# Open H5 file  — optional: server starts even if H5 is missing
# ---------------------------------------------------------------------------
h5    = None
total = 0

try:
    import h5py
    if os.path.isfile(config.H5_PATH):
        log.info(f"Opening H5 file: {config.H5_PATH}")
        h5    = h5py.File(config.H5_PATH, "r")
        total = len(h5["input_image"])
        log.info(f"{total:,} FashionGen images available ✓")
    else:
        log.warning(
            f"H5 file NOT found: {config.H5_PATH}\n"
            "  Image server will start but /image/<i> will return 503."
        )
except ImportError:
    log.warning("h5py not installed — image serving disabled.")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/image/<int:i>")
def get_image(i: int):
    """Return JPEG image for FashionGen sample index i."""
    if h5 is None:
        return jsonify({"error": "H5 dataset not loaded"}), 503
    if i < 0 or i >= total:
        return jsonify({"error": f"Index {i} out of range [0, {total})"}), 404

    arr = h5["input_image"][i]   # numpy uint8 array (H, W, 3)
    img = Image.fromarray(arr).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return send_file(buf, mimetype="image/jpeg")


@app.route("/total")
def get_total():
    """Return total number of images (original endpoint)."""
    return jsonify({"total": total})


@app.route("/health")
def health():
    return jsonify({"status": "ok", "total": total, "h5_loaded": h5 is not None})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    log.info(f"Image server on http://0.0.0.0:{config.IMAGE_SERVER_PORT}")
    log.info(f"  GET /image/<int:i>  →  JPEG of sample i")
    log.info(f"  GET /total          →  total count")
    app.run(host="0.0.0.0", port=config.IMAGE_SERVER_PORT, debug=False)
