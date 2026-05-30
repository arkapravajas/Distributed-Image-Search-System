# =============================================================================
# web_client/web_client.py
# Web-based UI for Distributed Image Search
# =============================================================================
"""
A lightweight Flask app that serves a browser UI and proxies API requests
to the existing master_server (port 5000) and image_server (port 6000).

This does NOT modify any existing code. It's a standalone web client.

Usage:
    cd GDDC/web_client
    python web_client.py

Then open http://localhost:8080 in your browser.
"""

import os
import sys
import logging
import requests
from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
MASTER_API = os.environ.get("MASTER_URL", "http://127.0.0.1:5000")
IMAGE_SERVER = os.environ.get("IMAGE_SERVER_URL", "http://127.0.0.1:6000")
WEB_PORT = int(os.environ.get("WEB_PORT", 8080))

logging.basicConfig(
    level=logging.INFO,
    format="[WEB-UI] %(asctime)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
app = Flask(__name__)
CORS(app)


# ---------------------------------------------------------------------------
# Serve the web UI
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Proxy API routes (avoids CORS issues between browser and master/image servers)
# ---------------------------------------------------------------------------
@app.route("/api/health")
def proxy_health():
    try:
        r = requests.get(f"{MASTER_API}/health", timeout=5)
        return jsonify(r.json())
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 503


@app.route("/api/search_text", methods=["POST"])
def proxy_search_text():
    try:
        data = request.get_json()
        log.info(f"Text search: query='{data.get('query')}' top_k={data.get('top_k')}")
        r = requests.post(f"{MASTER_API}/search_text", json=data, timeout=120)
        return jsonify(r.json())
    except Exception as e:
        log.error(f"Search failed: {e}")
        return jsonify({"error": str(e)}), 503


@app.route("/api/search", methods=["POST"])
def proxy_search_image():
    try:
        image_file = request.files.get("image")
        top_k = request.form.get("top_k", 5)
        log.info(f"Image search: top_k={top_k}")
        r = requests.post(
            f"{MASTER_API}/search",
            files={"image": (image_file.filename, image_file.read(), image_file.content_type)},
            data={"top_k": top_k},
            timeout=120,
        )
        return jsonify(r.json())
    except Exception as e:
        log.error(f"Image search failed: {e}")
        return jsonify({"error": str(e)}), 503


@app.route("/api/image/<int:image_id>")
def proxy_image(image_id):
    """Proxy image requests to the image server."""
    try:
        r = requests.get(f"{IMAGE_SERVER}/image/{image_id}", timeout=10)
        return Response(r.content, mimetype=r.headers.get("Content-Type", "image/jpeg"))
    except Exception as e:
        return jsonify({"error": str(e)}), 503


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    log.info("=" * 50)
    log.info("  Web Search UI")
    log.info(f"  Master API:   {MASTER_API}")
    log.info(f"  Image Server: {IMAGE_SERVER}")
    log.info(f"  Open browser: http://0.0.0.0:{WEB_PORT}")
    log.info("=" * 50)
    app.run(host="0.0.0.0", port=WEB_PORT, debug=False)
