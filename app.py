import os
from decimal import Decimal

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()

app = Flask(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "book_app"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "book_database"),
    "port": int(os.getenv("DB_PORT", "3307")),
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def json_safe(value):
    """Преобразует Decimal из MySQL в число для JSON."""
    if isinstance(value, Decimal):
        return float(value)
    return value


def normalize_rows(rows):
    for row in rows:
        for key, value in row.items():
            row[key] = json_safe(value)
    return rows


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/book/<int:book_id>")
def book_page(book_id):
    return render_template("product.html", book_id=book_id)


@app.get("/search")
def search():
    """GET /search?q=... — JSON со списком книг."""
    query = request.args.get("q", "").strip()
    limit = 50

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        if query:
            pattern = f"%{query}%"
            cursor.execute(
                """
                SELECT
                    b.id,
                    b.title,
                    b.isbn,
                    b.publication_year,
                    b.image_url,
                    p.name AS publisher,
                    GROUP_CONCAT(DISTINCT a.name ORDER BY a.name SEPARATOR ', ')
                        AS authors,
                    MIN(o.price) AS min_price,
                    COUNT(DISTINCT o.id) AS offers_count
                FROM books b
                LEFT JOIN publishers p ON p.id = b.publisher_id
                LEFT JOIN book_authors ba ON ba.book_id = b.id
                LEFT JOIN authors a ON a.id = ba.author_id
                LEFT JOIN offers o ON o.book_id = b.id
                WHERE b.title LIKE %s
                   OR b.description LIKE %s
                   OR b.isbn LIKE %s
                   OR a.name LIKE %s
                GROUP BY
                    b.id, b.title, b.isbn, b.publication_year,
                    b.image_url, p.name
                ORDER BY
                    CASE WHEN b.title LIKE %s THEN 0 ELSE 1 END,
                    b.title
                LIMIT %s
                """,
                (pattern, pattern, pattern, pattern, pattern, limit),
            )
        else:
            cursor.execute(
                """
                SELECT
                    b.id,
                    b.title,
                    b.isbn,
                    b.publication_year,
                    b.image_url,
                    p.name AS publisher,
                    GROUP_CONCAT(DISTINCT a.name ORDER BY a.name SEPARATOR ', ')
                        AS authors,
                    MIN(o.price) AS min_price,
                    COUNT(DISTINCT o.id) AS offers_count
                FROM books b
                LEFT JOIN publishers p ON p.id = b.publisher_id
                LEFT JOIN book_authors ba ON ba.book_id = b.id
                LEFT JOIN authors a ON a.id = ba.author_id
                LEFT JOIN offers o ON o.book_id = b.id
                GROUP BY
                    b.id, b.title, b.isbn, b.publication_year,
                    b.image_url, p.name
                ORDER BY b.id DESC
                LIMIT %s
                """,
                (limit,),
            )

        results = normalize_rows(cursor.fetchall())
        return jsonify({
            "query": query,
            "count": len(results),
            "results": results,
        })
    except mysql.connector.Error:
        app.logger.exception("Database error while searching books")
        return jsonify({"error": "Не удалось выполнить поиск в базе данных."}), 500
    finally:
        cursor.close()
        connection.close()


@app.get("/product/<int:book_id>")
def product(book_id):
    """GET /product/<id> — JSON с книгой и всеми предложениями."""
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                b.id,
                b.title,
                b.isbn,
                b.publication_year,
                b.pages,
                b.description,
                b.image_url,
                p.name AS publisher
            FROM books b
            LEFT JOIN publishers p ON p.id = b.publisher_id
            WHERE b.id = %s
            """,
            (book_id,),
        )
        book = cursor.fetchone()

        if book is None:
            return jsonify({"error": "Книга не найдена."}), 404

        cursor.execute(
            """
            SELECT GROUP_CONCAT(
                DISTINCT a.name ORDER BY a.name SEPARATOR ', '
            ) AS authors
            FROM book_authors ba
            JOIN authors a ON a.id = ba.author_id
            WHERE ba.book_id = %s
            """,
            (book_id,),
        )
        author_row = cursor.fetchone()
        book["authors"] = author_row["authors"] if author_row else None

        cursor.execute(
            """
            SELECT
                o.id,
                s.name AS source,
                o.price,
                o.source_url
            FROM offers o
            JOIN sources s ON s.id = o.source_id
            WHERE o.book_id = %s
            ORDER BY
                CASE WHEN o.price IS NULL THEN 1 ELSE 0 END,
                o.price ASC,
                s.name
            """,
            (book_id,),
        )
        offers = normalize_rows(cursor.fetchall())

        book = normalize_rows([book])[0]
        return jsonify({"book": book, "offers": offers})
    except mysql.connector.Error:
        app.logger.exception("Database error while loading book")
        return jsonify({"error": "Не удалось получить данные книги."}), 500
    finally:
        cursor.close()
        connection.close()


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.getenv("APP_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
