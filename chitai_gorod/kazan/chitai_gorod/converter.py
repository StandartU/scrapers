import json

import openpyxl
from tqdm import tqdm
from datetime import datetime, timedelta
from chitai_gorod.settings import SHOP_IDS

# TODAY = (datetime.now() - timedelta(1)).strftime("%Y.%m.%d")
# TODAY_RU = (datetime.now() - timedelta(1)).strftime("%d.%m.%Y")

TODAY = (datetime.now()).strftime("%Y.%m.%d")
TODAY_RU = (datetime.now()).strftime("%d.%m.%Y")

data = json.load(open(f"./data/books_{TODAY}.json", "r", encoding="utf-8"))
data += json.load(open(f"./data/books_{TODAY}_.json", "r", encoding="utf-8"))
data += json.load(open(f"./data/books_{TODAY}__.json", "r", encoding="utf-8"))

new_data = []

wb = openpyxl.Workbook()
wb.remove(wb.active)

sheets = {}

max_cats = 0

for entry in tqdm(data):
    categories = entry["metadata"]["categoryChain"][1:]

    if not categories:
        categories = ["Без категории", ""]
    main_cat = categories[0]

    max_cats = max(len(categories[1:]), max_cats)

    if not main_cat in sheets:
        sheet = wb.create_sheet(title=main_cat)
        sheets[main_cat] = sheet

fake_header = ["Подраздел"] * max_cats
real_header = [f"Подраздел {i+1}" for i in range(1, max_cats + 1)]
header_part = [
    "Название",
    "Артикул",
    "Цена",
    "Автор",
    "ISBN",
    "Тип переплета",
    "Описание",
    "Высота",
    "Ширина",
    "Длина",
    "Вес",
    "Количество страниц",
    "Ссылка на фото",
    "Ссылки на доп.фото",
    "Ссылка",
    "Наличие",
    "Магазины",
    "Возрастная категория",
    "Цена Магазин",
    "Является иноагентом",
]

fake_header += header_part
real_header += header_part

for entry in tqdm(data):
    metadata = entry["metadata"]
    pagedata = entry["pagedata"]
    availability = entry.get("availability", {})
    max_price = entry.get("max_price")

    categories = metadata["categoryChain"][1:]
    if not categories:
        categories = ["Без категории", ""]

    item = {f"Подраздел {i+1}": cat for i, cat in enumerate(categories[1:])}

    item["Вес"] = pagedata["details"].get("Вес, г")
    item["Вес"] = int(item["Вес"]) if item["Вес"] else None
    size = pagedata["details"].get("Размер")
    if size:
        parts = [float(_) for _ in size.split("x")]
        item["Высота"] = parts[0] * 10
        item["Ширина"] = parts[1] * 10
        item["Длина"] = parts[2] * 10

    item["sheet"] = categories[0]
    item["Название"] = metadata["title"]
    item["Артикул"] = metadata["id"]
    item["Цена"] = max_price if max_price is not None else metadata.get("price")
    authors = []
    for author in metadata["authors"]:
        row = [
            author.get("firstName"),
            author.get("middleName"),
            author.get("lastName"),
        ]
        row = [val for val in row if val]
        authors.append(" ".join(row))

    item["Автор"] = ", ".join(authors)
    item["ISBN"] = pagedata["details"].get("ISBN")
    item["Тип переплета"] = pagedata["details"].get("Тип обложки")
    item["Описание"] = metadata["description"]
    item["Описание"] = "".join([char for char in item["Описание"] if ord(char) > 31])
    item["Количество страниц"] = pagedata["details"].get("Количество страниц")
    item["Ссылка на фото"] = (
        f"https://content.img-gorod.ru{metadata['originalPicture']}"
    )
    extra_images = entry.get("extra_images", "")
    main_photo = f"https://content.img-gorod.ru{metadata['originalPicture']}"
    extra_list = [url for url in extra_images.split(", ") if url != main_photo]
    item["Ссылки на доп.фото"] = ", ".join(extra_list)
    item["Ссылка"] = entry["url"]
    points = availability.get("points")
    if not points:
        continue 
    item["Наличие"] = sum(
        [
            point["stock"]
            for point in availability["points"]
            if int(point["providerPickpointId"]) in SHOP_IDS
        ]
    )
    if not item["Наличие"]:
        continue

    item["Магазины"] = sum(
        [
            1 if point["stock"] >= 1 else 0
            for point in availability["points"]
            if int(point["providerPickpointId"]) in SHOP_IDS
        ]
    )

    item["Возрастная категория"] = pagedata["details"].get("Возрастные ограничения")
    prices = [point["cost"] for point in availability["points"] if point["stock"] >= 1]

    lowest_price = min(prices) if prices else None
    item["Цена Магазин"] = lowest_price

    item["Является иноагентом"] = (
        "Да"
        if any([author["isForeignAgent"] for author in metadata["authors"]])
        else "Нет"
    )

    new_data.append(item)

new_data = sorted(
    new_data,
    key=lambda x: (
        x["sheet"],
        x.get("Подраздел 1", ""),
        x.get("Подраздел 2", ""),
    ),
)

for sheet in sheets.values():
    sheet.append(fake_header)

for item in tqdm(new_data):
    row = [item.get(h, "") for h in real_header]
    sheets[item["sheet"]].append(row)

for sheet in sheets.values():
    for cell in sheet["1"]:
        cell.font = openpyxl.styles.Font(bold=True)

wb.save(f"Chitai-gorod.ru Казань {TODAY_RU}.xlsx")
