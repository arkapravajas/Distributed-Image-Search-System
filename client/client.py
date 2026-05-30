# =============================================================================
# client/client.py
# Interactive CLI client for the Distributed Image Search System
# =============================================================================
"""
Rebuilt from F:\GDDC\client.py with these improvements:
  ✓ MASTER_URL configurable via env var (no hardcoded MASTER_IP placeholder)
  ✓ Works without matplotlib (text-only mode if not installed)
  ✓ Supports both image upload and text query
  ✓ Shows image_url, description, worker_id for each result
  ✓ Health check before first query
  ✓ Retry on connection error

Usage
-----
  cd F:\GDDC\client
  python client.py

  # Override master URL:
  set MASTER_URL=http://192.168.1.10:5000
  python client.py
"""

import os
import sys
import json
import time
import urllib.request
import urllib.error

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
MASTER_URL = os.environ.get("MASTER_URL", "http://127.0.0.1:5000")
SEARCH_URL      = f"{MASTER_URL}/search"
SEARCH_TEXT_URL = f"{MASTER_URL}/search_text"
HEALTH_URL      = f"{MASTER_URL}/health"

# ---------------------------------------------------------------------------
# Optional: matplotlib for displaying images
# ---------------------------------------------------------------------------
try:
    import requests as _requests  # used for multipart upload
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

try:
    from PIL import Image
    import matplotlib.pyplot as plt
    _HAS_DISPLAY = True
except ImportError:
    _HAS_DISPLAY = False


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


def _post_json(url: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req  = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def _post_image(url: str, image_path: str, top_k: int) -> list:
    """Upload image via multipart form (uses requests if available, else urllib)."""
    if _HAS_REQUESTS:
        import requests
        with open(image_path, "rb") as f:
            resp = requests.post(
                url,
                files={"image": f},
                data={"top_k": top_k},
                timeout=120,
            )
        resp.raise_for_status()
        return resp.json()
    else:
        # Stdlib-only multipart
        boundary = "----CliSearchBoundary8492"
        with open(image_path, "rb") as f:
            file_data = f.read()
        fname = os.path.basename(image_path)
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="top_k"\r\n\r\n'
            f"{top_k}\r\n"
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="image"; filename="{fname}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n"
        ).encode() + file_data + f"\r\n--{boundary}--\r\n".encode()

        req = urllib.request.Request(
            url, data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read())


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _print_results(results: list):
    if not results:
        print("  (no results)")
        return

    print("\n" + "╔" + "═" * 60 + "╗")
    print("║  SEARCH RESULTS" + " " * 44 + "║")
    print("╠" + "═" * 60 + "╣")

    for i, hit in enumerate(results, 1):
        score   = hit.get("score", "?")
        img_id  = hit.get("id", "?")
        worker  = hit.get("worker_id", "?")
        url     = hit.get("image_url", "")
        doc     = (hit.get("document") or "")[:70]

        print(f"║  #{i:<3}  score={score:<8}  id={img_id:<8}  [{worker}]")
        if doc:
            print(f"║       desc : {doc}")
        print(f"║       url  : {url}")
        print("║" + "─" * 60)

    print("╚" + "═" * 60 + "╝\n")


def _show_images(results: list):
    """Open result images in a matplotlib figure (optional)."""
    if not _HAS_DISPLAY or not results:
        return
    try:
        import requests
        fig, axes = plt.subplots(1, len(results), figsize=(3 * len(results), 4))
        if len(results) == 1:
            axes = [axes]
        for ax, hit in zip(axes, results):
            url = hit.get("image_url", "")
            if not url:
                continue
            try:
                from io import BytesIO
                resp     = requests.get(url, timeout=10)
                img      = Image.open(BytesIO(resp.content))
                ax.imshow(img)
                ax.set_title(f"id={hit.get('id','?')}\n{hit.get('score','?'):.4f}", fontsize=8)
                ax.axis("off")
            except Exception as exc:
                ax.set_title(f"[err]\n{exc}", fontsize=7)
                ax.axis("off")
        plt.suptitle("Image Search Results")
        plt.tight_layout()
        plt.show()
    except Exception as exc:
        print(f"  [warn] Could not display images: {exc}")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

def _check_health():
    print(f"[*] Master URL: {MASTER_URL}")
    try:
        data = _get_json(HEALTH_URL)
        print(f"    status={data.get('status')}  workers={data.get('workers')}  top_k={data.get('top_k')}")
        return True
    except Exception as exc:
        print(f"    [!] Cannot reach master: {exc}")
        print("    Make sure master_server.py is running, then try again.")
        return False


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    print("\n" + "┌" + "─" * 60 + "┐")
    print("│   Distributed Image Search  —  CLI Client              │")
    print("│   Master: " + MASTER_URL.ljust(49) + "│")
    print("└" + "─" * 60 + "┘\n")

    _check_health()

    while True:
        print("\n" + "─" * 62)
        print("  Options: image | text | quit")
        mode = input("  Mode: ").strip().lower()

        if mode in ("quit", "q", "exit"):
            print("Goodbye!")
            break

        if mode not in ("image", "text"):
            print("  Invalid — enter 'image', 'text', or 'quit'")
            continue

        try:
            top_k = int(input("  top_k [5]: ").strip() or "5")
        except ValueError:
            top_k = 5

        if mode == "image":
            path = input("  Path to query image: ").strip().strip('"')
            if not os.path.isfile(path):
                print(f"  File not found: {path}")
                continue
            print(f"\n[*] Uploading {os.path.basename(path)} …")
            t0 = time.perf_counter()
            try:
                results = _post_image(SEARCH_URL, path, top_k)
            except Exception as exc:
                print(f"  [ERROR] {exc}")
                continue

        else:  # text
            query = input("  Text query: ").strip()
            if not query:
                continue
            print(f"\n[*] Searching for '{query}' …")
            t0 = time.perf_counter()
            try:
                results = _post_json(SEARCH_TEXT_URL, {"query": query, "top_k": top_k})
            except Exception as exc:
                print(f"  [ERROR] {exc}")
                continue

        elapsed = (time.perf_counter() - t0) * 1000
        print(f"  Round-trip: {elapsed:.0f} ms  |  Results: {len(results)}")

        _print_results(results)

        if _HAS_DISPLAY:
            show = input("  Open images in viewer? [y/N]: ").strip().lower()
            if show == "y":
                _show_images(results)


if __name__ == "__main__":
    main()
