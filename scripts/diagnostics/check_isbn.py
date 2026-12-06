import json
import re
from pathlib import Path

files = [
    "labirint",
    "chitai_gorod",
    "book24"
]

for site in files:
    path = Path("data/raw") / f"{site}.json"

    with open(path, "r", encoding="utf-8") as file:
        books = json.load(file)

    for book in books:
        isbn = book.get("isbn")

        if isbn:
            normalized = re.sub(r"[^0-9Xx]", "", str(isbn))

            if len(normalized) > 20:
                print("\nИсточник:", site)
                print("Название:", book.get("title"))
                print("ISBN:", repr(isbn))
                print("Длина:", len(normalized))