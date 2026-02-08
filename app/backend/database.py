import sqlite3
import threading
from contextlib import contextmanager

class Database:
    def __init__(self, db_file="finance_tracker.db"):
        self.db_file = db_file
        self.lock = threading.Lock()
        self.init_db()

    @contextmanager
    def get_connection(self):
        with self.lock:
            conn = sqlite3.connect(self.db_file, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Users Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Businesses Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS businesses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    currency TEXT DEFAULT 'USD',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
            """)

            # Categories Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                    is_default INTEGER DEFAULT 0
                )
            """)

            # Transactions Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    business_id INTEGER NOT NULL,
                    category_id INTEGER,
                    amount REAL NOT NULL,
                    date TEXT NOT NULL,
                    description TEXT,
                    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (business_id) REFERENCES businesses(id),
                    FOREIGN KEY (category_id) REFERENCES categories(id)
                )
            """)

            # Sessions Table for Auth
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
            """)

            # Seed default categories
            self._seed_categories(cursor)
            
            conn.commit()

    def _seed_categories(self, cursor):
        cursor.execute("SELECT count(*) FROM categories")
        if cursor.fetchone()[0] == 0:
            defaults = [
                ('Sales', 'income'), ('Consulting', 'income'),
                ('Rent', 'expense'), ('Salaries', 'expense'),
                ('Utilities', 'expense'), ('Marketing', 'expense'),
                ('Office Supplies', 'expense'), ('Travel', 'expense')
            ]
            cursor.executemany("INSERT INTO categories (name, type, is_default) VALUES (?, ?, 1)", defaults)

# singleton instance
db = Database()
