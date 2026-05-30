# Distributed Image Search — Complete Setup Guide

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Prerequisites](#2-prerequisites)
3. [Project Structure](#3-project-structure)
4. [Single Machine Setup — Windows](#4-single-machine-setup--windows)
5. [Single Machine Setup — Linux](#5-single-machine-setup--linux)
6. [Multi-Machine Setup — Windows](#6-multi-machine-setup--windows)
7. [Multi-Machine Setup — Linux](#7-multi-machine-setup--linux)
8. [Mixed Setup — Linux Master + Windows Workers](#8-mixed-setup)
9. [Web Browser UI](#9-web-browser-ui)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. System Overview

This system performs distributed image search using:

- **CLIP Model** — Encodes text/image queries into embeddings
- **ChromaDB** — Stores image embeddings as vector database shards
- **Dask** — Distributes search tasks across worker nodes
- **Flask** — Serves the API and web interface

### Architecture

```
                    +------------------+
                    |     CLIENT       |
                    | (Browser / CLI)  |
                    +--------+---------+
                             |
                    +--------v---------+
                    |   MASTER NODE    |
                    | - Dask Scheduler |
                    | - Flask API:5000 |
                    | - Image Srv:6000 |
                    | - Web UI:8080    |
                    | - CLIP Model     |
                    +----+--------+----+
                         |        |
                +--------v--+  +--v--------+
                |  WORKER 1  |  |  WORKER 2  |
                | ChromaDB   |  | ChromaDB   |
                | shard      |  | shard      |
                | (node_0)   |  | (node_1)   |
                +------------+  +------------+
```

### How a Search Works

1. Client sends query (text or image) to Master
2. Master encodes query using CLIP model into an embedding
3. Master fans out the embedding to all Workers via Dask
4. Each Worker searches its local ChromaDB shard
5. Master collects and merges results from all Workers
6. Client receives sorted results with image URLs

---

## 2. Prerequisites

### Python Version

- **Python 3.10.x** (required)
- Python 3.9 also works but 3.10 is recommended
- Python 3.12+ will NOT work (torch incompatibility)

### Hardware

| Machine | Minimum RAM | Disk Space |
|---------|------------|------------|
| Master  | 4 GB       | ~15 GB (model + dataset + DB) |
| Worker  | 2 GB       | ~250 MB (ChromaDB shard only) |

### Required Files (already provided)

| File | Size | Purpose |
|------|------|---------|
| `archive/fashiongen_256_256_train.h5` | 14 GB | Image dataset |
| `master/model/` | ~605 MB | Fine-tuned CLIP model |
| `worker_1/node_0/` | ~209 MB | ChromaDB shard 1 |
| `worker_2/node_1/` | ~209 MB | ChromaDB shard 2 |

---

## 3. Project Structure

```
GDDC/
|
|-- master/
|   |-- config.py              # Master configuration
|   |-- master_server.py       # Flask API server (port 5000)
|   |-- image_server.py        # Image serving from H5 (port 6000)
|   |-- utils.py               # CLIP encoding functions
|   |-- model/                 # Fine-tuned CLIP model files
|
|-- worker_1/
|   |-- config.py              # Worker 1 configuration
|   |-- worker_task.py         # Dask search task
|   |-- node_0/                # ChromaDB shard (130K vectors)
|
|-- worker_2/
|   |-- config.py              # Worker 2 configuration
|   |-- worker_task.py         # Dask search task
|   |-- node_1/                # ChromaDB shard (130K vectors)
|
|-- client/
|   |-- client.py              # CLI client (text-based)
|
|-- web_client/
|   |-- web_client.py          # Web browser UI server (port 8080)
|   |-- templates/
|       |-- index.html         # Web UI page
|
|-- archive/
|   |-- fashiongen_256_256_train.h5   # Image dataset (14 GB)
|
|-- requirements.txt           # Python dependencies
|
|-- Windows scripts:
|   |-- 1_start_scheduler.bat
|   |-- 2_start_worker1.bat
|   |-- 3_start_worker2.bat
|   |-- 4_start_master.bat
|   |-- 5_start_client.bat
|   |-- 6_start_image_server.bat
|   |-- 7_start_web_ui.bat
|
|-- Linux scripts:
|   |-- 1_start_scheduler.sh
|   |-- 2_start_worker1.sh
|   |-- 3_start_worker2.sh
|   |-- 4_start_master.sh
|   |-- 5_start_client.sh
|   |-- 6_start_image_server.sh
|   |-- 7_start_web_ui.sh
```

---

## 4. Single Machine Setup — Windows

Everything runs on ONE Windows computer.

### Step 4.1: Create Virtual Environment

Open Command Prompt in the GDDC folder:

```bat
cd F:\GDDC
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

### Step 4.2: Run ChromaDB Migration (one time only)

```bat
python migrate_chromadb.py
```

This fixes database compatibility. Only needed once.

### Step 4.3: Start Services

Open 5 separate Command Prompt windows and run one command in each:

**Terminal 1 — Scheduler:**
```bat
1_start_scheduler.bat
```
Wait for: `Scheduler at: tcp://0.0.0.0:8786`

**Terminal 2 — Worker 1:**
```bat
2_start_worker1.bat
```
Wait for: `Registered to: tcp://...`

**Terminal 3 — Worker 2:**
```bat
3_start_worker2.bat
```
Wait for: `Registered to: tcp://...`

**Terminal 4 — Master Server:**
```bat
4_start_master.bat
```
Wait for: `Workers currently connected: 2`

**Terminal 5 — Image Server:**
```bat
6_start_image_server.bat
```
Wait for: `Image server on http://0.0.0.0:6000`

### Step 4.4: Use the System

**Option A — CLI Client:**
```bat
5_start_client.bat
```

**Option B — Web Browser UI:**
```bat
7_start_web_ui.bat
```
Then open http://127.0.0.1:8080 in your browser.

### Config Files — No Changes Needed

All config files default to `127.0.0.1` which is correct for single machine.

---

## 5. Single Machine Setup — Linux

Everything runs on ONE Linux computer.

### Step 5.1: Create Virtual Environment

Open a terminal in the GDDC folder:

```bash
cd ~/Desktop/GDDC
python3 -m venv myenv
source myenv/bin/activate
pip install -r requirements.txt
```

### Step 5.2: Make Scripts Executable (one time only)

```bash
chmod +x *.sh
```

### Step 5.3: Run ChromaDB Migration (one time only)

```bash
python3 migrate_chromadb.py
```

### Step 5.4: Start Services

Open 5 separate terminals and run one command in each:

**Terminal 1 — Scheduler:**
```bash
./1_start_scheduler.sh
```

**Terminal 2 — Worker 1:**
```bash
./2_start_worker1.sh
```

**Terminal 3 — Worker 2:**
```bash
./3_start_worker2.sh
```

**Terminal 4 — Master Server:**
```bash
./4_start_master.sh
```

**Terminal 5 — Image Server:**
```bash
./6_start_image_server.sh
```

### Step 5.5: Use the System

**Web Browser (recommended on Linux):**
```bash
./7_start_web_ui.sh
```
Open http://127.0.0.1:8080 in your browser.

**CLI Client:**
```bash
./5_start_client.sh
```

### Config Files — No Changes Needed

All config files default to `127.0.0.1` which is correct for single machine.

---

## 6. Multi-Machine Setup — Windows

### Machines Required

| Machine | Role | Example IP |
|---------|------|------------|
| PC-A | Master (Scheduler + API + Image Server) | 192.168.0.234 |
| PC-B | Worker 1 | 192.168.0.100 |
| PC-C | Worker 2 | 192.168.0.101 |

### Step 6.1: Find Master Machine IP

On PC-A, open Command Prompt and run:

```bat
ipconfig
```

Note the `IPv4 Address` (e.g. `192.168.0.234`).

### Step 6.2: Files on Each Machine

**PC-A (Master) — Keep everything:**
```
F:\GDDC\  (entire folder as-is)
```

**PC-B (Worker 1) — Copy only these:**
```
GDDC\
|-- worker_1\
|   |-- config.py
|   |-- worker_task.py
|   |-- node_0\          (entire folder — ~209 MB)
|-- requirements.txt
```

**PC-C (Worker 2) — Copy only these:**
```
GDDC\
|-- worker_2\
|   |-- config.py
|   |-- worker_task.py
|   |-- node_1\          (entire folder — ~209 MB)
|-- requirements.txt
```

### Step 6.3: Setup Python on Worker Machines

On PC-B and PC-C:

```bat
cd GDDC
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

### Step 6.4: Config Changes

Replace `192.168.0.234` below with YOUR Master machine's actual IP.

**On PC-A — Edit `master\config.py` line 27:**
```python
# Change from:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "127.0.0.1")

# Change to:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "192.168.0.234")
```

**On PC-B — Edit `worker_1\config.py` line 34:**
```python
# Change from:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "127.0.0.1")

# Change to:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "192.168.0.234")
```

**On PC-C — Edit `worker_2\config.py` line 31:**
```python
# Change from:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "127.0.0.1")

# Change to:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "192.168.0.234")
```

IMPORTANT: Use the SAME Master IP in all three files.

### Step 6.5: Start Services

**On PC-A (Master) — Terminal 1: Scheduler**
```bat
1_start_scheduler.bat
```

**On PC-B (Worker 1) — Terminal:**
```bat
cd GDDC\worker_1
..\venv\Scripts\activate.bat
python -m distributed.cli.dask_worker tcp://192.168.0.234:8786 --nthreads 2 --name worker_1 --no-dashboard --death-timeout 60
```

**On PC-C (Worker 2) — Terminal:**
```bat
cd GDDC\worker_2
..\venv\Scripts\activate.bat
python -m distributed.cli.dask_worker tcp://192.168.0.234:8786 --nthreads 2 --name worker_2 --no-dashboard --death-timeout 60
```

**On PC-A (Master) — Terminal 2: Master Server**
```bat
4_start_master.bat
```

**On PC-A (Master) — Terminal 3: Image Server**
```bat
6_start_image_server.bat
```

**On PC-A (Master) — Terminal 4: Web UI**
```bat
7_start_web_ui.bat
```

### Step 6.6: Access from Any Machine

Open browser on ANY machine on the network:
```
http://192.168.0.234:8080
```

### Step 6.7: Firewall

Open these ports on PC-A (Master):
- **8786** — Dask Scheduler
- **5000** — Master API
- **6000** — Image Server
- **8080** — Web UI

---

## 7. Multi-Machine Setup — Linux

### Machines Required

| Machine | Role | Example IP |
|---------|------|------------|
| Linux-A | Master | 172.20.239.43 |
| Linux-B | Worker 1 | 172.20.239.50 |
| Linux-C | Worker 2 | 172.20.239.51 |

### Step 7.1: Find Master Machine IP

On Linux-A:

```bash
hostname -I
```

Note the IP (e.g. `172.20.239.43`).

### Step 7.2: Files on Each Machine

**Linux-A (Master) — Keep everything:**
```
~/Desktop/GDDC/  (entire folder)
```

**Linux-B (Worker 1) — Copy only these:**
```
GDDC/
|-- worker_1/
|   |-- config.py
|   |-- worker_task.py
|   |-- node_0/          (entire folder — ~209 MB)
|-- requirements.txt
```

**Linux-C (Worker 2) — Copy only these:**
```
GDDC/
|-- worker_2/
|   |-- config.py
|   |-- worker_task.py
|   |-- node_1/          (entire folder — ~209 MB)
|-- requirements.txt
```

To copy files between Linux machines use `scp`:
```bash
# From Master, copy worker_1 files to Linux-B:
scp -r worker_1/ requirements.txt user@172.20.239.50:~/Desktop/GDDC/

# From Master, copy worker_2 files to Linux-C:
scp -r worker_2/ requirements.txt user@172.20.239.51:~/Desktop/GDDC/
```

### Step 7.3: Setup Python on Worker Machines

On Linux-B and Linux-C:

```bash
cd ~/Desktop/GDDC
python3 -m venv myenv
source myenv/bin/activate
pip install -r requirements.txt
```

### Step 7.4: Config Changes

Replace `172.20.239.43` below with YOUR Master machine's actual IP.

**On Linux-A — Edit `master/config.py` line 27:**
```python
# Change from:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "127.0.0.1")

# Change to:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "172.20.239.43")
```

**On Linux-B — Edit `worker_1/config.py` line 34:**
```python
# Change from:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "127.0.0.1")

# Change to:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "172.20.239.43")
```

**On Linux-C — Edit `worker_2/config.py` line 31:**
```python
# Change from:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "127.0.0.1")

# Change to:
SCHEDULER_HOST = os.environ.get("SCHEDULER_HOST", "172.20.239.43")
```

### Step 7.5: Start Services

**On Linux-A (Master) — Terminal 1: Scheduler**
```bash
./1_start_scheduler.sh
```

**On Linux-B (Worker 1) — Terminal:**
```bash
cd ~/Desktop/GDDC/worker_1
source ../myenv/bin/activate
python3 -m distributed.cli.dask_worker tcp://172.20.239.43:8786 \
    --nthreads 2 --name worker_1 --no-dashboard --death-timeout 60
```

**On Linux-C (Worker 2) — Terminal:**
```bash
cd ~/Desktop/GDDC/worker_2
source ../myenv/bin/activate
python3 -m distributed.cli.dask_worker tcp://172.20.239.43:8786 \
    --nthreads 2 --name worker_2 --no-dashboard --death-timeout 60
```

**On Linux-A (Master) — Terminal 2: Master Server**
```bash
./4_start_master.sh
```

**On Linux-A (Master) — Terminal 3: Image Server**
```bash
./6_start_image_server.sh
```

**On Linux-A (Master) — Terminal 4: Web UI**
```bash
./7_start_web_ui.sh
```

### Step 7.6: Access from Any Machine

Open browser on ANY machine on the network:
```
http://172.20.239.43:8080
```

### Step 7.7: Firewall

```bash
sudo ufw allow 8786    # Dask Scheduler
sudo ufw allow 5000    # Master API
sudo ufw allow 6000    # Image Server
sudo ufw allow 8080    # Web UI
```

---

## 8. Mixed Setup

You can mix Windows and Linux machines freely. The rules are:

- Use `.bat` scripts on Windows machines
- Use `.sh` scripts on Linux machines
- Use `venv` as the virtual environment name on Windows
- Use `myenv` (or whatever you named it) on Linux
- The config changes are IDENTICAL regardless of OS
- Use `python` on Windows, `python3` on Linux

---

## 9. Web Browser UI

The Web UI is the recommended way to use the system. It works on any device with a browser.

### Features

- Text search — describe what you are looking for
- Image search — upload an image to find similar items
- Image grid — results displayed with thumbnails
- Adjustable result count via slider
- Works on desktop, laptop, tablet, phone

### Access

After starting the Web UI on the Master machine:
```
http://<MASTER_IP>:8080
```

No installation needed on client devices. Just open the URL in a browser.

Multiple users can search simultaneously.

---

## 10. Troubleshooting

### Problem: "No module named 'worker_task'"

**Cause:** The Dask worker was started from the wrong directory.

**Fix:** Make sure you `cd` into the `worker_1/` or `worker_2/` folder BEFORE starting the dask worker:
```bash
cd worker_1    # IMPORTANT — must be inside the worker folder
python3 -m distributed.cli.dask_worker tcp://MASTER_IP:8786 ...
```

### Problem: "TypeError: object of type 'int' has no len()"

**Cause:** ChromaDB database was built with an older version.

**Fix:** Run the migration script:
```bash
python3 migrate_chromadb.py
```

### Problem: "Connection refused" on client

**Cause:** Master server is not running, or wrong IP/port.

**Fix:** Check that:
1. Master server is running (`4_start_master` script)
2. The IP address is correct
3. The port is `5000` (not `500`)
4. No trailing spaces in the URL

### Problem: Images show "[err]" or don't load

**Cause:** Image server is not running.

**Fix:** Start the image server:
- Windows: `6_start_image_server.bat`
- Linux: `./6_start_image_server.sh`

### Problem: 0 results returned

**Cause:** Workers failed silently. Check the master terminal for error messages.

**Common causes:**
- Workers not connected (check scheduler)
- Workers started from wrong directory
- ChromaDB migration not run
- Wrong `SCHEDULER_HOST` in config

### Problem: "FigureCanvasAgg is non-interactive"

**Cause:** No graphical display available (SSH or headless Linux).

**Fix:** Use the Web Browser UI instead:
```bash
./7_start_web_ui.sh
```
Then open http://MASTER_IP:8080 in a browser.

### Problem: "URL can't contain control characters"

**Cause:** Trailing space in the URL or environment variable.

**Fix:** Remove any spaces after the URL when setting `MASTER_URL`.

---

## Quick Reference — Startup Order

| Step | Service | Port | Script (Windows) | Script (Linux) |
|------|---------|------|-------------------|----------------|
| 1 | Scheduler | 8786 | `1_start_scheduler.bat` | `./1_start_scheduler.sh` |
| 2 | Worker 1 | — | `2_start_worker1.bat` | `./2_start_worker1.sh` |
| 3 | Worker 2 | — | `3_start_worker2.bat` | `./3_start_worker2.sh` |
| 4 | Master API | 5000 | `4_start_master.bat` | `./4_start_master.sh` |
| 5 | Image Server | 6000 | `6_start_image_server.bat` | `./6_start_image_server.sh` |
| 6 | Web UI | 8080 | `7_start_web_ui.bat` | `./7_start_web_ui.sh` |
| 7 | CLI Client | — | `5_start_client.bat` | `./5_start_client.sh` |

IMPORTANT: Always start in this order. Scheduler first, then workers, then master.

---

## Quick Reference — Config Changes for Multi-Machine

Only 3 files need editing. Change `127.0.0.1` to the Master machine's IP:

| File | Line | Change |
|------|------|--------|
| `master/config.py` | 27 | `SCHEDULER_HOST = ... "MASTER_IP"` |
| `worker_1/config.py` | 34 | `SCHEDULER_HOST = ... "MASTER_IP"` |
| `worker_2/config.py` | 31 | `SCHEDULER_HOST = ... "MASTER_IP"` |

No other code changes are needed. `web_client.py`, `master_server.py`, `image_server.py`, `worker_task.py`, `client.py` — all remain unchanged.
