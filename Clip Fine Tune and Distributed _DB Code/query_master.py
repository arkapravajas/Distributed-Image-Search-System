import requests
from PIL import Image

WORKERS = [
    "http://192.168.1.101:5000",
    "http://192.168.1.102:5000",
    "http://192.168.1.103:5000",
    "http://192.168.1.104:5000",
    "http://192.168.1.105:5000"
]

def query_all(image_path):
    files = {"image": open(image_path, "rb")}

    results = []

    for w in WORKERS:
        r = requests.post(f"{w}/search", files=files)
        results.extend(r.json())

    return results

# FINAL TOP-K
results = query_all("test.jpg")

final_top5 = results[:5]

print("Final Top 5:", final_top5)