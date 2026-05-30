# =============================================================================
# demo_local/run_demo.py
# Single-machine demo launcher — starts all 4 components in subprocesses
# =============================================================================
"""
Launches the full system on ONE machine with colour-coded output:

  Subprocess 1 — Dask Scheduler    (magenta)
  Subprocess 2 — Dask Worker 1     (cyan)   → worker_1/
  Subprocess 3 — Dask Worker 2     (blue)   → worker_2/
  Subprocess 4 — Master Server     (green)  → master/
  Subprocess 5 — Image Server      (yellow) → master/ (optional)

Press Ctrl+C to stop all services.

Usage
-----
  cd F:\GDDC\demo_local
  python run_demo.py

  # Skip the image server (if H5 file is absent):
  python run_demo.py --no-image-server
"""

import os
import sys
import time
import signal
import argparse
import subprocess
import threading
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
DEMO_DIR   = Path(__file__).parent.resolve()
ROOT       = DEMO_DIR.parent                  # F:\GDDC
MASTER_DIR = ROOT / "master"
W1_DIR     = ROOT / "worker_1"
W2_DIR     = ROOT / "worker_2"
CLIENT_DIR = ROOT / "client"
LOG_DIR    = DEMO_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

PYTHON = sys.executable

# ---------------------------------------------------------------------------
# ANSI colours
# ---------------------------------------------------------------------------
C = {
    "scheduler":  "\033[35m",   # magenta
    "worker_1":   "\033[36m",   # cyan
    "worker_2":   "\033[34m",   # blue
    "master":     "\033[32m",   # green
    "imgserver":  "\033[33m",   # yellow
    "reset":      "\033[0m",
}


def _reader(proc: subprocess.Popen, label: str):
    colour = C.get(label, "\033[37m")
    reset  = C["reset"]
    for line in iter(proc.stdout.readline, b""):
        sys.stdout.write(f"{colour}[{label}]{reset} {line.decode('utf-8','replace')}")
        sys.stdout.flush()


def _start(label: str, cmd: list, cwd: Path) -> subprocess.Popen:
    print(f"{C.get(label,'')}"
          f"[{label}] Starting: {' '.join(str(c) for c in cmd)}"
          f"{C['reset']}")
    proc = subprocess.Popen(
        [str(c) for c in cmd],
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=1,
    )
    t = threading.Thread(target=_reader, args=(proc, label), daemon=True)
    t.start()
    return proc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-image-server", action="store_true",
                        help="Skip starting image_server.py (H5 file not required)")
    args = parser.parse_args()

    procs = []
    try:
        # 1. Scheduler
        sched = _start("scheduler", [
            PYTHON, "-m", "distributed.cli.dask_scheduler",
            "--host", "0.0.0.0", "--port", "8786",
        ], ROOT)
        procs.append(sched)
        print("[demo] Waiting 4 s for scheduler…")
        time.sleep(4)

        # 2. Worker 1
        w1 = _start("worker_1", [
            PYTHON, "-m", "distributed.cli.dask_worker",
            "tcp://127.0.0.1:8786",
            "--nthreads", "2",
            "--name", "worker_1", "--no-dashboard",
        ], W1_DIR)
        procs.append(w1)
        time.sleep(2)

        # 3. Worker 2
        w2 = _start("worker_2", [
            PYTHON, "-m", "distributed.cli.dask_worker",
            "tcp://127.0.0.1:8786",
            "--nthreads", "2",
            "--name", "worker_2", "--no-dashboard",
        ], W2_DIR)
        procs.append(w2)
        time.sleep(2)

        # 4. Image Server (optional)
        if not args.no_image_server:
            imgs = _start("imgserver", [
                PYTHON, str(MASTER_DIR / "image_server.py"),
            ], MASTER_DIR)
            procs.append(imgs)
            time.sleep(1)

        # 5. Master Server
        master = _start("master", [
            PYTHON, str(MASTER_DIR / "master_server.py"),
        ], MASTER_DIR)
        procs.append(master)
        time.sleep(6)

        # ------------------------------------------------------------------
        # Print usage instructions
        # ------------------------------------------------------------------
        print("\n" + "=" * 65)
        print("  ALL SERVICES RUNNING")
        print("=" * 65)
        print("  Dask Dashboard : http://127.0.0.1:8787")
        print("  Master API     : http://127.0.0.1:5000")
        print("  Image Server   : http://127.0.0.1:6000")
        print("  Health Check   : http://127.0.0.1:5000/health")
        print("=" * 65)
        print("\n  Run the client in a NEW terminal:")
        print(f"    cd {CLIENT_DIR}")
        print(f"    python client.py")
        print("\n  Or test with curl:")
        print('    curl -X POST http://127.0.0.1:5000/search_text \\')
        print('         -H "Content-Type: application/json" \\')
        print('         -d \'{"query":"red floral dress","top_k":5}\'')
        print("\n  Press Ctrl+C to stop all services.\n")

        # Keep alive until Ctrl+C
        if hasattr(signal, "pause"):
            signal.pause()
        else:
            input("Press Enter to stop…\n")

    except KeyboardInterrupt:
        print("\n[demo] Shutting down…")
    finally:
        for p in reversed(procs):
            try:
                p.terminate(); p.wait(timeout=5)
            except Exception:
                pass
        print("[demo] All processes stopped.")


if __name__ == "__main__":
    main()
