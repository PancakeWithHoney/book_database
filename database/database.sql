
CREATE DATABASE IF NOT EXISTS book_database
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE book_database;


-- Издательства
CREATE TABLE publishers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE
);


-- Авторы
CREATE TABLE authors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL
);


-- Книги
CREATE TABLE books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    isbn VARCHAR(20) UNIQUE,
    title VARCHAR(500) NOT NULL,
    publisher_id INT,
    publication_year SMALLINT,
    pages INT,
    description TEXT,
    image_url TEXT,

    FOREIGN KEY (publisher_id)
        REFERENCES publishers(id)
);


-- Связь книг и авторов
CREATE TABLE book_authors (
    book_id INT NOT NULL,
    author_id INT NOT NULL,

    PRIMARY KEY (book_id, author_id),

    FOREIGN KEY (book_id)
        REFERENCES books(id),

    FOREIGN KEY (author_id)
        REFERENCES authors(id)
);


-- Интернет-магазины
CREATE TABLE sources (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);


-- Предложения магазинов
CREATE TABLE offers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT NOT NULL,
    source_id INT NOT NULL,
    price DECIMAL(10, 2),
    source_url TEXT NOT NULL,

    FOREIGN KEY (book_id)
        REFERENCES books(id),

    FOREIGN KEY (source_id)
        REFERENCES sources(id),

    INDEX idx_offers_book (book_id),
    INDEX idx_offers_source (source_id)
);
