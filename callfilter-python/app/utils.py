import csv
from pathlib import Path
from typing import Iterable

from openpyxl import load_workbook


def read_lines(file_path: str) -> Iterable[str]:
    ext = Path(file_path).suffix.lower()

    if ext == ".txt":
        with open(file_path, encoding="utf-8") as f:
            for line in f:
                value = line.strip()
                if value:
                    yield str(value)

    elif ext == ".csv":
        with open(file_path, encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                if row:
                    yield str(row[0].strip())

    elif ext == ".xlsx":
        wb = load_workbook(file_path, read_only=True)
        ws = wb.active

        for row in ws.iter_rows(values_only=True): # type: ignore
            if row and row[0]:
                yield str(row[0]).strip()