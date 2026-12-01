from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent.parent / "shop.db"

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def init_db():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE CHECK(length(trim(name)) > 0)
        );
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name TEXT NOT NULL CHECK(length(trim(name)) > 0),
            price REAL NOT NULL CHECK(price >= 0),
            stock INTEGER NOT NULL CHECK(stock >= 0),
            description TEXT NOT NULL DEFAULT '',
            FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE RESTRICT
        );
        CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
        CREATE INDEX IF NOT EXISTS idx_products_price ON products(price);
        """)
        count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        if count == 0:
            conn.executemany("INSERT INTO categories(name) VALUES (?)", [
                ("Смартфоны",), ("Ноутбуки",), ("Аксессуары",), ("Периферия",)
            ])
            conn.executemany("""
                INSERT INTO products(category_id, name, price, stock, description)
                VALUES (?, ?, ?, ?, ?)
            """, [
                (1, "Nova X12", 45990, 12, "Смартфон с OLED-дисплеем и камерой высокого разрешения."),
                (1, "Pixelite A5", 27990, 7, "Компактный смартфон для повседневных задач."),
                (2, "AeroBook 14", 84990, 5, "Лёгкий ноутбук для работы и учёбы."),
                (3, "Беспроводная мышь", 1990, 30, "Эргономичная мышь с тихими переключателями."),
                (4, "Механическая клавиатура", 6990, 0, "Клавиатура с механическими переключателями.")
            ])
