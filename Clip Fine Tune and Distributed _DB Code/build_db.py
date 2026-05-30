import chromadb
import h5py
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor
from tqdm import tqdm
import os

# =========================
# DEVICE
# =========================
device = "cuda" if torch.cuda.is_available() else "cpu"
print("Using device:", device)

# =========================
# DB PATH (SAVE IN GDDC_)
# =========================
db_path = os.path.abspath("../chroma_master")
print("DB will be saved at:", db_path)

# =========================
# LOAD MODEL
# =========================
model = CLIPModel.from_pretrained("../model").to(device)
processor = CLIPProcessor.from_pretrained("../model")
model.eval()

# =========================
# 🔥 FIX: PERSISTENT CLIENT
# =========================
client = chromadb.PersistentClient(path=db_path)

collection = client.get_or_create_collection("fashion")

# =========================
# LOAD DATASET
# =========================
DATA_PATH = "../archive/fashiongen_256_256_train.h5"
h5 = h5py.File(DATA_PATH, "r")

total_samples = len(h5["input_image"])
print("Total samples:", total_samples)

# =========================
# SETTINGS
# =========================
batch_size = 32   # reduce if GPU memory issue

# =========================
# BUILD DATABASE
# =========================
for i in tqdm(range(0, total_samples, batch_size)):

    images = []
    texts = []
    ids = []

    # -------- LOAD BATCH --------
    for j in range(i, min(i + batch_size, total_samples)):
        try:
            # IMAGE
            img_array = h5["input_image"][j]
            image = Image.fromarray(img_array).convert("RGB")
            images.append(image)

            # TEXT
            raw_text = h5["input_description"][j]
            if isinstance(raw_text, bytes):
                text = raw_text.decode("utf-8", errors="ignore").strip()
            else:
                text = str(raw_text)

            texts.append(text)
            ids.append(str(j))

        except Exception as e:
            print(f"⚠️ Skipping {j}: {e}")
            continue

    # -------- SKIP EMPTY --------
    if len(images) == 0:
        continue

    # -------- PROCESS --------
    try:
        inputs = processor(
            images=images,
            return_tensors="pt",
            padding=True
        )
    except Exception as e:
        print(f"⚠️ Processor error: {e}")
        continue

    inputs = {k: v.to(device) for k, v in inputs.items()}

    # -------- EMBEDDINGS --------
    with torch.no_grad():
        image_embeddings = model.get_image_features(**inputs)

    # -------- NORMALIZE --------
    image_embeddings = image_embeddings / image_embeddings.norm(dim=-1, keepdim=True)

    # -------- STORE --------
    collection.add(
        embeddings=image_embeddings.cpu().numpy().tolist(),
        ids=ids,
        documents=texts
    )

print("\n✅ DATABASE CREATED & SAVED SUCCESSFULLY!")
