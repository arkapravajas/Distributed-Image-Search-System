# Distributed Image Search System
### Built on top of F:\GDDC — FashionGen / Fine-tuned CLIP + ChromaDB + Dask

---

## What's already on your machine ✅

| Asset | Location | Status |
|-------|----------|--------|
| Fine-tuned CLIP model | `F:\GDDC\model\` | ✅ 605 MB safetensors |
| Worker 1 CLIP model | `F:\GDDC\Worker 1\model\` | ✅ 605 MB safetensors |
| Worker 2 CLIP model | `F:\GDDC\Worker 2\model\` | ✅ 605 MB safetensors |
| Worker 1 ChromaDB shard | `F:\GDDC\Worker 1\node_0\` | ✅ 208 MB populated |
| Worker 2 ChromaDB shard | `F:\GDDC\Worker 2\node_1\` | ✅ 209 MB populated |
| FashionGen H5 dataset | `F:\GDDC\archive\` | ✅ present |
| Master ChromaDB | `F:\GDDC\chroma_master\` | (not used by new system) |

**No indexing needed — data is already distributed.**

---

## New Folder Structure

```
F:\GDDC\
│
├── master\                    ← Master node (new location)
│   ├── master_server.py       ← Flask API + Dask orchestration
│   ├── image_server.py        ← Serves H5 images by index
│   ├── utils.py               ← CLIP loader + aggregation
│   ├── config.py              ← All paths & ports
│   └── model\                 ← (placeholder — master loads from F:\GDDC\model\)
│
├── worker_1\                  ← Worker 1 node
│   ├── worker_task.py         ← ChromaDB search (Dask task)
│   └── config.py              ← Points to Worker 1\node_0\ + model
│
├── worker_2\                  ← Worker 2 node
│   ├── worker_task.py
│   └── config.py              ← Points to Worker 2\node_1\ + model
│
├── client\
│   └── client.py              ← Interactive CLI
│
├── demo_local\
│   ├── run_demo.py            ← Auto-launch all services
│   └── instructions.txt       ← Manual step-by-step guide
│
├── requirements.txt
├── setup_venv.bat             ← First-time setup (Windows)
├── 1_start_scheduler.bat
├── 2_start_worker1.bat
├── 3_start_worker2.bat
├── 4_start_master.bat
└── 5_start_client.bat

(legacy files preserved at F:\GDDC root — not used by new system)
  master_server.py  image_server.py  client.py  worker_task.py
```

---

## Architecture

```
CLIENT (client\client.py)
    │
    │  POST /search_text  {"query": "red floral dress"}
    │  POST /search       image file upload
    ▼
MASTER NODE (master\master_server.py)
    │
    │  1. Load fine-tuned CLIP from F:\GDDC\model\
    │  2. Encode query → 512-dim L2-normalised embedding
    │  3. Submit search_worker(embedding, top_k) via Dask
    │
    ├─── Dask Scheduler  tcp://127.0.0.1:8786
    │
    ├─── WORKER 1 (worker_1\worker_task.py)
    │       └── Searches: F:\GDDC\Worker 1\node_0\  (ChromaDB "fashion")
    │           Returns: [{id, score, document, worker_id, image_url}, …]
    │
    └─── WORKER 2 (worker_2\worker_task.py)
            └── Searches: F:\GDDC\Worker 2\node_1\  (ChromaDB "fashion")
                Returns: [{id, score, document, worker_id, image_url}, …]
    │
    │  4. Aggregate: merge + sort by score ascending, return top-K
    ▼
CLIENT receives JSON list, prints ranked results + image URLs
    │
    │  image_url = http://127.0.0.1:6000/image/<id>
    ▼
IMAGE SERVER (master\image_server.py  port 6000)
    └── Streams JPEG from F:\GDDC\archive\fashiongen_256_256_train.h5
```

---

## Quick Start

### 1. First-time setup
```cmd
double-click  setup_venv.bat
```
Or manually:
```cmd
cd F:\GDDC
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start everything (5 separate terminals)

| Terminal | Double-click |
|----------|-------------|
| 1 | `1_start_scheduler.bat` |
| 2 | `2_start_worker1.bat` |
| 3 | `3_start_worker2.bat` |
| 4 | `4_start_master.bat` |
| 5 | `5_start_client.bat` |

### 3. Search
```
Mode: text
Text query: blue denim jacket
top_k [5]: 5
```

---

## API Reference

### `POST /search_text`
```json
{ "query": "red floral dress", "top_k": 5 }
```

### `POST /search`
```
multipart/form-data  key="image"  (JPEG/PNG file)
```

### `GET /health`
```json
{ "status": "ok", "workers": 2, "top_k": 10, "model": "F:\\GDDC\\model" }
```

### Response format
```json
[
  {
    "id":        "12345",
    "score":     0.1823,
    "document":  "A red floral maxi dress with spaghetti straps…",
    "worker_id": "worker_1",
    "image_url": "http://127.0.0.1:6000/image/12345"
  }
]
```
*score = cosine distance (lower = more similar)*

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SCHEDULER_HOST` | `127.0.0.1` | Dask scheduler IP |
| `SCHEDULER_PORT` | `8786` | Dask scheduler port |
| `FLASK_PORT` | `5000` | Master API port |
| `IMAGE_SERVER_PORT` | `6000` | Image server port |
| `TOP_K` | `10` | Final results count |
| `WORKER_TOP_K` | `5` | Per-worker results |
| `MASTER_URL` | `http://127.0.0.1:5000` | Client → master URL |
| `IMAGE_SERVER_BASE_URL` | `http://127.0.0.1:6000` | Image URL prefix |

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `No workers connected` | Start workers BEFORE the master server |
| `ChromaDB shard NOT found` | Verify `F:\GDDC\Worker 1\node_0\` exists |
| `Model directory not found` | Verify `F:\GDDC\model\config.json` exists |
| `flask_cors` not found | `pip install flask-cors` |
| `h5py` not found | `pip install h5py` |
| Workers connected but no results | Check ChromaDB collection name = "fashion" |
| `Address already in use` | Change port via env var or kill existing process |
