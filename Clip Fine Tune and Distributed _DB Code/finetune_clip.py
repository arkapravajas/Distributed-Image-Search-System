import torch
import h5py
import time
from PIL import Image
from tqdm import tqdm
from transformers import CLIPModel, CLIPProcessor

# =========================
# DEVICE
# =========================
device = "cuda" if torch.cuda.is_available() else "cpu"
print("Using device:", device)

# =========================
# SPEED BOOST
# =========================
torch.backends.cudnn.benchmark = True

# =========================
# LOAD MODEL
# =========================
model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(device)
processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")

# =========================
# FREEZE ALL
# =========================
for param in model.parameters():
    param.requires_grad = False

# =========================
# UNFREEZE LAST 4 LAYERS
# =========================
for layer in model.vision_model.encoder.layers[8:12]:
    for param in layer.parameters():
        param.requires_grad = True

for layer in model.text_model.encoder.layers[8:12]:
    for param in layer.parameters():
        param.requires_grad = True

for param in model.visual_projection.parameters():
    param.requires_grad = True

for param in model.text_projection.parameters():
    param.requires_grad = True

# =========================
# LOAD DATASET
# =========================
DATA_PATH = "../archive/fashiongen_256_256_train.h5"
h5 = h5py.File(DATA_PATH, "r")

total_samples = len(h5["input_image"])
print("Total samples:", total_samples)

# =========================
# TRAIN SETTINGS
# =========================
batch_size = 16
epochs = 2
lr = 5e-6

optimizer = torch.optim.AdamW(
    filter(lambda p: p.requires_grad, model.parameters()),
    lr=lr
)

# =========================
# TRAIN LOOP
# =========================
model.train()

for epoch in range(epochs):
    total_loss = 0
    steps = 0

    epoch_start_time = time.time()

    for i in tqdm(range(0, total_samples, batch_size), desc=f"Epoch {epoch+1}"):

        images = []
        texts = []

        # =========================
        # SAFE BATCH BUILDING
        # =========================
        for j in range(i, min(i + batch_size, total_samples)):
            try:
                img_array = h5["input_image"][j]
                image = Image.fromarray(img_array).convert("RGB")
                images.append(image)

                raw_text = h5["input_description"][j]

                if isinstance(raw_text, bytes):
                    text = raw_text.decode("utf-8", errors="ignore").strip()
                else:
                    text = str(raw_text)

                texts.append(text)

            except Exception as e:
                print(f"⚠️ Skipping bad sample {j}: {e}")
                continue

        # =========================
        # ENSURE VALID BATCH
        # =========================
        if len(images) < 2 or len(images) != len(texts):
            continue

        # =========================
        # PROCESS
        # =========================
        try:
            inputs = processor(
                text=texts,
                images=images,
                return_tensors="pt",
                padding=True,
                truncation=True
            )
        except Exception as e:
            print(f"⚠️ Processor error: {e}")
            continue

        inputs = {k: v.to(device) for k, v in inputs.items()}

        # =========================
        # 🔥 FIX: ENABLE LOSS
        # =========================
        outputs = model(**inputs, return_loss=True)
        loss = outputs.loss

        if loss is None:
            print("⚠️ Skipping batch (loss=None)")
            continue

        # =========================
        # BACKPROP
        # =========================
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        total_loss += loss.item()
        steps += 1

        # =========================
        # ETA
        # =========================
        elapsed_time = time.time() - epoch_start_time
        avg_step_time = elapsed_time / steps

        remaining_steps = (total_samples // batch_size) - steps
        eta_minutes = (avg_step_time * remaining_steps) / 60

        if steps % 50 == 0:
            print(f"Step {steps} | Loss: {loss.item():.4f} | ETA: {eta_minutes:.2f} min")

    # =========================
    # SAFE AVG LOSS
    # =========================
    avg_loss = total_loss / steps if steps > 0 else 0

    epoch_time = (time.time() - epoch_start_time) / 60

    print(f"\nEpoch {epoch+1} Average Loss: {avg_loss:.4f}")
    print(f"Epoch {epoch+1} Time: {epoch_time:.2f} minutes")

# =========================
# SAVE MODEL
# =========================
SAVE_PATH = "../model"

model.save_pretrained(SAVE_PATH)
processor.save_pretrained(SAVE_PATH)

print("\n✅ MODEL TRAINED SUCCESSFULLY & SAVED AT:", SAVE_PATH)
