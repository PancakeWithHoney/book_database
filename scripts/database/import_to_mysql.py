
import json
import re
from pathlib import Path
from decimal import Decimal, InvalidOperation

import mysql.connector


# Подключение к MySQL
DB_CONFIG = {
    "host": "localhost",
    "user": "book_app",
    "password": "BookProject_2026!",
    "database": "book_database",
    "port": 3307
}


# Файлы и названия магазинов
SOURCES = {
    "labirint": "Лабиринт",
    "chitai_gorod": "Читай-город",
    "book24": "Book24"
}



def normalize_isbn(isbn):
    if not isbn:
        return None

    # В одной записи может находиться несколько ISBN
    candidates = re.split(r"[,;]", str(isbn))

    for candidate in candidates:
        value = re.sub(r"[^0-9Xx]", "", candidate).upper()

        # Проверка ISBN-13
        if len(value) == 13 and value[:3] in ("978", "979"):
            digits = [int(char) for char in value]

            checksum = sum(
                digit * (1 if i % 2 == 0 else 3)
                for i, digit in enumerate(digits[:12])
            )

            if (10 - checksum % 10) % 10 == digits[12]:
                return value

        # Проверка ISBN-10
        elif len(value) == 10:
            if not value[:9].isdigit():
                continue

            if not (value[9].isdigit() or value[9] == "X"):
                continue

            digits = [int(char) for char in value[:9]]
            last_digit = 10 if value[9] == "X" else int(value[9])

            checksum = sum(
                digit * (10 - i)
                for i, digit in enumerate(digits)
            ) + last_digit

            if checksum % 11 == 0:
                return value

    return None



def parse_number(value):
    if value is None or value == "":
        return None

    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def parse_price(value):
    if value is None or value == "":
        return None

    value = str(value)
    value = value.replace("\xa0", "").replace("\u202f", "")
    value = value.replace(" ", "")
    value = re.sub(r"[^\d,.]", "", value)
    value = value.replace(",", ".")

    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def get_publisher_id(cursor, publisher_name):
    if not publisher_name:
        return None

    cursor.execute(
        "SELECT id FROM publishers WHERE name = %s",
        (publisher_name,)
    )
    result = cursor.fetchone()

    if result:
        return result[0]

    cursor.execute(
        "INSERT INTO publishers (name) VALUES (%s)",
        (publisher_name,)
    )
    return cursor.lastrowid


def get_author_id(cursor, author_name):
    if not author_name:
        return []

    # Разделяем список авторов по запятым и точкам с запятой
    authors = re.split(r"[,;]", str(author_name))

    author_ids = []

    for author in authors:
        name = author.strip()

        if not name:
            continue

        cursor.execute(
            "SELECT id FROM authors WHERE name = %s",
            (name,)
        )
        result = cursor.fetchone()

        if result:
            author_ids.append(result[0])
        else:
            cursor.execute(
                "INSERT INTO authors (name) VALUES (%s)",
                (name,)
            )
            author_ids.append(cursor.lastrowid)

    return author_ids


def get_book_id(cursor, book, publisher_id):
    isbn = normalize_isbn(book.get("isbn"))
    title = book.get("title")

    if not title:
        return None

    if isbn:
        cursor.execute(
            "SELECT id FROM books WHERE isbn = %s",
            (isbn,)
        )
    else:
        cursor.execute(
            """
            SELECT id FROM books
            WHERE isbn IS NULL
              AND title = %s
              AND publisher_id <=> %s
            LIMIT 1
            """,
            (title, publisher_id)
        )

    result = cursor.fetchone()

    if result:
        return result[0]

    cursor.execute(
        """
        INSERT INTO books
        (isbn, title, publisher_id, publication_year,
         pages, description, image_url)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            isbn,
            title,
            publisher_id,
            parse_number(book.get("year")),
            parse_number(book.get("pages")),
            book.get("description"),
            book.get("image_url")
        )
    )

    return cursor.lastrowid


def save_offer(cursor, book_id, source_id, book):
    source_url = book.get("source_url")

    if not source_url:
        return

    price = parse_price(book.get("price"))

    cursor.execute(
        """
        SELECT id FROM offers
        WHERE book_id = %s
          AND source_id = %s
          AND source_url = %s
        """,
        (book_id, source_id, source_url)
    )

    result = cursor.fetchone()

    if result:
        cursor.execute(
            "UPDATE offers SET price = %s WHERE id = %s",
            (price, result[0])
        )
    else:
        cursor.execute(
            """
            INSERT INTO offers
            (book_id, source_id, price, source_url)
            VALUES (%s, %s, %s, %s)
            """,
            (book_id, source_id, price, source_url)
        )


def import_data():
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor()

    total_records = 0

    try:
        for source_key, source_name in SOURCES.items():
            file_path = Path("data/raw") / f"{source_key}.json"

            print(f"\nИмпортируем: {source_name}")

            with open(file_path, "r", encoding="utf-8") as file:
                books = json.load(file)

            cursor.execute(
                "SELECT id FROM sources WHERE name = %s",
                (source_name,)
            )
            result = cursor.fetchone()

            if result:
                source_id = result[0]
            else:
                cursor.execute(
                    "INSERT INTO sources (name) VALUES (%s)",
                    (source_name,)
                )
                source_id = cursor.lastrowid

            imported = 0

            for book in books:
                publisher_id = get_publisher_id(
                    cursor,
                    book.get("publisher")
                )

                book_id = get_book_id(
                    cursor,
                    book,
                    publisher_id
                )

                if not book_id:
                    continue

                author_ids = get_author_id(
                    cursor,
                    book.get("author")
                )

                for author_id in author_ids:
                    cursor.execute(
                        """
                        INSERT IGNORE INTO book_authors
                        (book_id, author_id)
                        VALUES (%s, %s)
                        """,
                        (book_id, author_id)
                    )

                save_offer(
                    cursor,
                    book_id,
                    source_id,
                    book
                )

                imported += 1

            connection.commit()

            total_records += imported

            print(f"Обработано записей: {imported}")

        print("\nИмпорт завершён!")
        print(f"Всего обработано записей: {total_records}")

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    import_data()
