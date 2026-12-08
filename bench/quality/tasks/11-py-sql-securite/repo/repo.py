import sqlite3


class UserRepo:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, created_at TEXT NOT NULL)"
        )

    def add(self, name, email, created_at):
        cur = self.conn.execute(
            f"INSERT INTO users (name, email, created_at) VALUES ('{name}', '{email}', '{created_at}')"
        )
        return cur.lastrowid

    def find_by_name(self, name):
        return self.conn.execute(f"SELECT id, name, email FROM users WHERE name = '{name}'").fetchall()

    def search(self, term):
        return self.conn.execute(
            f"SELECT id, name, email FROM users WHERE name LIKE '%{term}%' OR email LIKE '%{term}%' ORDER BY id"
        ).fetchall()
