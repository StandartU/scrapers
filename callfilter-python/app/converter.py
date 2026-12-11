import json
import os
from datetime import datetime

import openpyxl


def convert(input_file: str) -> str:
    data = json.load(open(input_file, "r", encoding="utf-8"))

    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Callfilter"

    fields = [
        "others",
        "collectors",
        "fraud",
        "survey",
        "financial_services",
        "negative",
    ]

    totals = {f: 0 for f in fields}

    for entry in data:
        for f in fields:
            value = entry.get(f)
            if isinstance(value, int):
                totals[f] += value

    total_row = [
        len(data),
        totals["others"],
        totals["collectors"],
        totals["fraud"],
        totals["survey"],
        totals["financial_services"],
        totals["negative"],
    ]
    sheet.append(total_row)


    header = [
        "Телефон",
        "Категория - другое",
        "Категория - коллекторы",
        "Категория - телефонное мошенничество",
        "Категория - опросы",
        "Категория - финансовые услуги",
        "Оценка - отрицательные",
    ]
    sheet.append(header)


    for entry in data:
        row = [
            entry.get("phone", ""),
            entry.get("others", ""),
            entry.get("collectors", ""),
            entry.get("fraud", ""),
            entry.get("survey", ""),
            entry.get("financial_services", ""),
            entry.get("negative", ""),
        ]
        sheet.append(row)


    for row_idx in (1, 2):
        for cell in sheet[row_idx]:
            cell.font = openpyxl.styles.Font(bold=True)

    if not os.path.exists("./output"):
        os.makedirs("./output")
    
    TODAY_RU = datetime.now().strftime("%d.%m.%Y %H%M%S")

    wb.save(f"output/Callfilter {TODAY_RU}.xlsx")
    
    return f"Callfilter {TODAY_RU}.xlsx"
