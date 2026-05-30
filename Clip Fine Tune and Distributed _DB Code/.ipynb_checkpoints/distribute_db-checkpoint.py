import chromadb, numpy as np, os, shutil

client = chromadb.Client(
    chromadb.config.Settings(persist_directory="../chroma_master")
)

collection = client.get_collection("fashion")

data = collection.get(include=["embeddings"])

embs = data["embeddings"]
ids = data["ids"]

splits = np.array_split(range(len(ids)), 5)

for i, split in enumerate(splits):
    path = f"../node_{i}"
    os.makedirs(path, exist_ok=True)

    client_node = chromadb.Client(
        chromadb.config.Settings(persist_directory=path)
    )

    col = client_node.get_or_create_collection("fashion")

    for idx in split:
        col.add(
            embeddings=[embs[idx]],
            ids=[ids[idx]]
        )

    client_node.persist()

print("Distributed DB to workers!")