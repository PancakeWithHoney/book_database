
import csv
import os
import re
import mysql.connector

from rapidfuzz import fuzz
from collections import defaultdict


DB_CONFIG = {
    "host": "localhost",
    "user": "book_app",
    "password": "BookProject_2026!",
    "database": "book_database",
    "port": 3307
}

SIMILARITY_THRESHOLD = 90

REPORT_DIR = os.path.join("data", "processed")
REPORT_FILE = os.path.join(
    REPORT_DIR,
    "deduplication_candidates.csv"
)


def normalize_title(title):
    title = (title or "").lower().replace("ё", "е")
    title = re.sub(r"[^\w\s]", " ", title)
    title = re.sub(r"\s+", " ", title)
    return title.strip()


def extract_markers(title):
    """Извлекает признаки, отличающие разные товары."""

    title = (title or "").lower().replace("ё", "е")

    volume_pattern = (
        r"\b(?:том|тома|т\.|книга|выпуск|часть|volume|vol\.?)"
        r"\s*№?\s*(\d+|[ivxlcdm]+)\b"
    )

    volumes = set(re.findall(volume_pattern, title))

    # Форматы бумаги: А1, А2, А3 и т. д.
    formats = set(re.findall(r"\b[аa][1-7]\b", title))

    return {
        "volumes": volumes,
        "formats": formats
    }


def has_conflicting_markers(title1, title2):
    markers1 = extract_markers(title1)
    markers2 = extract_markers(title2)

    # Разные номера томов — разные товары.
    if (
        markers1["volumes"]
        and markers2["volumes"]
        and markers1["volumes"] != markers2["volumes"]
    ):
        return True

    # Разные форматы — разные товары.
    if (
        markers1["formats"]
        and markers2["formats"]
        and markers1["formats"] != markers2["formats"]
    ):
        return True

    return False


def save_report(candidates):
    os.makedirs(REPORT_DIR, exist_ok=True)

    fieldnames = [
        "id1",
        "title1",
        "id2",
        "title2",
        "publisher_id",
        "similarity",
        "decision"
    ]

    with open(
        REPORT_FILE,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for item in candidates:
            writer.writerow({
                **item,
                "decision": ""
            })

    print(f"\nОтчёт сохранён: {REPORT_FILE}")


def find_similar_books():
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, title, isbn, publisher_id
            FROM books
            WHERE isbn IS NULL OR TRIM(isbn) = ''
            ORDER BY publisher_id, id
        """)

        books = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    # Группируем книги по издательству.
    groups = defaultdict(list)

    for book in books:
        if book["publisher_id"] is not None:
            groups[book["publisher_id"]].append(book)

    candidates = []
    skipped = 0

    for publisher_id, group in groups.items():
        for i in range(len(group)):
            book1 = group[i]
            title1 = normalize_title(book1["title"])

            for j in range(i + 1, len(group)):
                book2 = group[j]

                if has_conflicting_markers(
                    book1["title"],
                    book2["title"]
                ):
                    skipped += 1
                    continue

                title2 = normalize_title(book2["title"])

                if not title1 or not title2:
                    continue

                similarity = fuzz.ratio(title1, title2)

                if similarity >= SIMILARITY_THRESHOLD:
                    candidates.append({
                        "id1": book1["id"],
                        "title1": book1["title"],
                        "id2": book2["id"],
                        "title2": book2["title"],
                        "publisher_id": publisher_id,
                        "similarity": round(similarity, 2)
                    })

    candidates.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    print("\nПОТЕНЦИАЛЬНЫЕ ДУБЛИКАТЫ")
    print("=" * 70)

    if not candidates:
        print("Похожие товары не найдены.")
    else:
        for item in candidates:
            print(f"\nID {item['id1']}: {item['title1']}")
            print(f"ID {item['id2']}: {item['title2']}")
            print(f"Сходство: {item['similarity']}%")
            print("-" * 70)

    print(f"\nВсего найдено пар: {len(candidates)}")
    print(
        "Пар исключено из-за различий в характеристиках: "
        f"{skipped}"
    )

    save_report(candidates)


if __name__ == "__main__":
    find_similar_books()
