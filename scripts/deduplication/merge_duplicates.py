
import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "book_app",
    "password": "BookProject_2026!",
    "database": "book_database",
    "port": 3307
}


def merge_books(duplicate_id, main_id):
    """
    Объединяет две записи о книге.

    duplicate_id — запись, которую объединяем и удаляем.
    main_id — запись, которую сохраняем.
    """

    if duplicate_id == main_id:
        raise ValueError("Нельзя объединить запись саму с собой.")

    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute(
            "SELECT * FROM books WHERE id IN (%s, %s) FOR UPDATE",
            (duplicate_id, main_id)
        )
        books = cursor.fetchall()

        if len(books) != 2:
            raise ValueError("Одна или обе книги не найдены.")

        books_by_id = {book["id"]: book for book in books}
        duplicate = books_by_id[duplicate_id]
        main = books_by_id[main_id]

        # Защита от объединения разных книг с разными ISBN.
        if (
            duplicate["isbn"]
            and main["isbn"]
            and duplicate["isbn"] != main["isbn"]
        ):
            raise ValueError("ISBN различаются. Объединение запрещено.")

        # Переносим недостающие данные в основную запись.
        fields = [
            "isbn",
            "publisher_id",
            "publication_year",
            "pages",
            "description",
            "image_url"
        ]

        updates = {}

        for field in fields:
            if not main[field] and duplicate[field]:
                updates[field] = duplicate[field]

        if updates:
            set_clause = ", ".join(
                f"{field} = %s" for field in updates
            )
            values = list(updates.values()) + [main_id]

            cursor.execute(
                f"UPDATE books SET {set_clause} WHERE id = %s",
                values
            )

        # Переносим предложения магазинов.
        cursor.execute(
            "SELECT * FROM offers WHERE book_id = %s",
            (duplicate_id,)
        )
        offers = cursor.fetchall()

        for offer in offers:
            cursor.execute("""
                SELECT id FROM offers
                WHERE book_id = %s
                  AND source_id = %s
                  AND source_url = %s
                LIMIT 1
            """, (
                main_id,
                offer["source_id"],
                offer["source_url"]
            ))

            existing_offer = cursor.fetchone()

            if existing_offer:
                if offer["price"] is not None:
                    cursor.execute("""
                        UPDATE offers
                        SET price = %s
                        WHERE id = %s
                    """, (offer["price"], existing_offer["id"]))
            else:
                cursor.execute("""
                    UPDATE offers
                    SET book_id = %s
                    WHERE id = %s
                """, (main_id, offer["id"]))

        # Переносим связи с авторами.
        cursor.execute("""
            SELECT author_id
            FROM book_authors
            WHERE book_id = %s
        """, (duplicate_id,))

        authors = cursor.fetchall()

        for author in authors:
            cursor.execute("""
                INSERT IGNORE INTO book_authors (book_id, author_id)
                VALUES (%s, %s)
            """, (main_id, author["author_id"]))

        # Удаляем старые связи.
        cursor.execute(
            "DELETE FROM book_authors WHERE book_id = %s",
            (duplicate_id,)
        )

        # Удаляем объединённую запись.
        cursor.execute(
            "DELETE FROM books WHERE id = %s",
            (duplicate_id,)
        )

        connection.commit()

        print(
            f"Книга ID {duplicate_id} успешно объединена "
            f"с книгой ID {main_id}."
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    print("Скрипт объединения книг готов.")
    print("Автоматическое объединение пока не запускается.")
