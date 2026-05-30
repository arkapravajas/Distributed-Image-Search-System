import chromadb
import numpy as np
import os
from tqdm import tqdm

# =========================
# LOAD MASTER DB
# =========================
client = chromadb.PersistentClient(path="../chroma_master")
collection = client.get_collection("fashion")

data = collection.get(include=["embeddings", "documents"])

embs = data["embeddings"]
ids = data["ids"]
docs = data["documents"]

total = len(ids)
print("Total items:", total)

# =========================
# SHUFFLE
# =========================
indices = np.arange(total)
np.random.shuffle(indices)

splits = np.array_split(indices, 5)

# =========================
# FAST DISTRIBUTION
# =========================
batch_size = 1000   # 🔥 KEY CHANGE

for i, split in enumerate(splits):

    print(f"\n🚀 Starting Node {i}")

    path = f"../node_{i}"
    os.makedirs(path, exist_ok=True)

    client_node = chromadb.PersistentClient(path=path)
    col = client_node.get_or_create_collection("fashion")

    batch_emb, batch_ids, batch_docs = [], [], []

    for idx in tqdm(split, desc=f"Node {i}"):

        batch_emb.append(embs[idx])
        batch_ids.append(ids[idx])
        batch_docs.append(docs[idx])

        # 🔥 BATCH INSERT
        if len(batch_emb) == batch_size:
            col.add(
                embeddings=batch_emb,
                ids=batch_ids,
                documents=batch_docs
            )
            batch_emb, batch_ids, batch_docs = [], [], []

    # 🔥 INSERT REMAINING
    if len(batch_emb) > 0:
        col.add(
            embeddings=batch_emb,
            ids=batch_ids,
            documents=batch_docs
        )

    print(f"✅ Node {i} completed")

print("\n🔥 DISTRIBUTION DONE FAST 🚀")
