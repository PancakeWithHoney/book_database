
import mysql.connector
import uuid

from merge_duplicates import merge_books

DB_CONFIG = {
    "host": "localhost",
    "user": "book_app",
    "password": "BookProject_2026!",
    "database": "book_database",
    "port": 3307
}


def test_merge():
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor()

    token = uuid.uuid4().hex[:8]
    publisher_name = f"TEST_Publisher_{token}"
    author1_name = f"TEST_Author_Main_{token}"
    author2_name = f"TEST_Author_Duplicate_{token}"

    main_id = None
    duplicate_id = None
    publisher_id = None
    author_ids = []

    try:
        # Создаём тестовое издательство.
        cursor.execute(
            "INSERT INTO publishers (name) VALUES (%s)",
            (publisher_name,)
        )
        publisher_id = cursor.lastrowid

        # Создаём двух тестовых авторов.
        for author_name in [author1_name, author2_name]:
            cursor.execute(
                "INSERT INTO authors (name) VALUES (%s)",
                (author_name,)
            )
            author_ids.append(cursor.lastrowid)

        # Создаём основную тестовую книгу.
        cursor.execute("""
            INSERT INTO books (title, publisher_id)
            VALUES (%s, %s)
        """, (f"TEST_Main_{token}", publisher_id))

        main_id = cursor.lastrowid

        # Создаём запись, которую будем объединять.
        cursor.execute("""
            INSERT INTO books (
                title, publisher_id, description, pages
            )
            VALUES (%s, %s, %s, %s)
        """, (
            f"TEST_Duplicate_{token}",
            publisher_id,
            "TEST_DESCRIPTION",
            100
        ))

        duplicate_id = cursor.lastrowid

        # Привязываем к каждой книге отдельного автора.
        cursor.execute("""
            INSERT INTO book_authors (book_id, author_id)
            VALUES (%s, %s)
        """, (main_id, author_ids[0]))

        cursor.execute("""
            INSERT INTO book_authors (book_id, author_id)
            VALUES (%s, %s)
        """, (duplicate_id, author_ids[1]))

        # Получаем ID существующего источника.
        cursor.execute("SELECT id FROM sources LIMIT 1")
        source = cursor.fetchone()

        if source is None:
            raise RuntimeError("В таблице sources нет источников.")

        source_id = source[0]

        # Добавляем предложение для дублирующей записи.
        cursor.execute("""
            INSERT INTO offers (book_id, source_id, price, source_url)
            VALUES (%s, %s, %s, %s)
        """, (
            duplicate_id,
            source_id,
            499.00,
            f"https://test.invalid/{token}"
        ))

        connection.commit()

        print("Тестовые записи созданы.")
        print(f"Основная книга: ID {main_id}")
        print(f"Дублирующая книга: ID {duplicate_id}")

        # Проверяем функцию объединения.
        merge_books(duplicate_id, main_id)

        # Проверяем результат.
        cursor.execute(
            "SELECT * FROM books WHERE id = %s",
            (main_id,)
        )
        main_book = cursor.fetchone()

        if main_book is None:
            raise AssertionError("Основная книга не найдена.")

        # Проверяем перенос описания и количества страниц.
        if main_book[6] != "TEST_DESCRIPTION" or main_book[5] != 100:
            raise AssertionError("Не все характеристики перенесены.")

        # Проверяем, что дублирующая запись удалена.
        cursor.execute(
            "SELECT id FROM books WHERE id = %s",
            (duplicate_id,)
        )

        if cursor.fetchone() is not None:
            raise AssertionError("Дублирующая запись не удалена.")

        # Проверяем предложения.
        cursor.execute(
            "SELECT COUNT(*) FROM offers WHERE book_id = %s",
            (main_id,)
        )
        offers_count = cursor.fetchone()[0]

        if offers_count != 1:
            raise AssertionError("Предложение не перенесено.")

        # Проверяем связи с авторами.
        cursor.execute(
            "SELECT COUNT(*) FROM book_authors WHERE book_id = %s",
            (main_id,)
        )
        authors_count = cursor.fetchone()[0]

        if authors_count != 2:
            raise AssertionError("Связи с авторами перенесены неверно.")

        print("\nТЕСТ ПРОЙДЕН!")
        print("Характеристики перенесены.")
        print("Предложение магазина перенесено.")
        print("Оба автора связаны с основной книгой.")
        print("Дублирующая запись удалена.")

    finally:
        # Удаляем тестовые данные, даже если тест завершился ошибкой.
        connection.rollback()

        if main_id is not None or duplicate_id is not None:
            book_ids = [
                book_id for book_id in [main_id, duplicate_id]
                if book_id is not None
            ]
            placeholders = ", ".join(["%s"] * len(book_ids))

            cursor.execute(
                f"DELETE FROM offers WHERE book_id IN ({placeholders})",
                tuple(book_ids)
            )
            cursor.execute(
                f"DELETE FROM book_authors WHERE book_id IN ({placeholders})",
                tuple(book_ids)
            )
            cursor.execute(
                f"DELETE FROM books WHERE id IN ({placeholders})",
                tuple(book_ids)
            )

        for author_id in author_ids:
            cursor.execute(
                "DELETE FROM authors WHERE id = %s",
                (author_id,)
            )

        if publisher_id is not None:
            cursor.execute(
                "DELETE FROM publishers WHERE id = %s",
                (publisher_id,)
            )

        connection.commit()
        cursor.close()
        connection.close()

        print("\nТестовые данные удалены из базы.")


if __name__ == "__main__":
    test_merge()
