import mysql.connector

connection = mysql.connector.connect(
    host="localhost",
    user="book_app",
    password="BookProject_2026!",
    database="book_database",
    port=3307
)

if connection.is_connected():
    print("Успешное подключение к MySQL!")

connection.close()