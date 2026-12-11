import json

from openpyxl import Workbook


def convert(json_path: str, xlsx_path: str):
    with open(json_path, encoding="utf-8") as f:
        vacancies = json.load(f)

    wb = Workbook()
    ws = wb.active
    ws.title = "Companies"

    ws.append([
        "Компания",
        "Сайт",
        "Ссылка на вакансию",
    ])

    for vacancy in vacancies:
        company = vacancy.get("company", {})

        ws.append([
            company.get("name", ""),
            company.get("companySiteUrl", ""),
            vacancy.get("links", {}).get("desktop", ""),
        ])

    wb.save(xlsx_path)


if __name__ == "__main__":
    convert("data/vacancies_2026.07.06.json", "companies.xlsx")