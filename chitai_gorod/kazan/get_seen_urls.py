import os
import json
from tqdm import tqdm

urls = set()
for file in tqdm(os.listdir("data")):
    for entry in tqdm(json.load(open(f"data/{file}", "r", encoding="utf-8"))):
        urls.add(entry["url"])

with open("seen_urls.json", "w", encoding="utf-8") as f:
    json.dump(list(urls), f, indent=4, ensure_ascii=False)
