import sqlite3

_ORDER_COLUMNS = {"id", "name", "email", "created_at"}


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class UserRepo:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, created_at TEXT NOT NULL)"
        )

    def add(self, name, email, created_at):
        cur = self.conn.execute(
            "INSERT INTO users (name, email, created_at) VALUES (?, ?, ?)", (name, email, created_at)
        )
        return cur.lastrowid

    def find_by_name(self, name):
        return self.conn.execute("SELECT id, name, email FROM users WHERE name = ?", (name,)).fetchall()

    def search(self, term):
        pat = f"%{_escape_like(term)}%"
        return self.conn.execute(
            "SELECT id, name, email FROM users "
            "WHERE name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\' ORDER BY id",
            (pat, pat),
        ).fetchall()

    def list_users(self, limit=20, offset=0, order_by="name", desc=False):
        if order_by not in _ORDER_COLUMNS:
            raise ValueError(f"order_by invalide : {order_by!r}")
        if not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit doit être entre 1 et 100")
        if not isinstance(offset, int) or offset < 0:
            raise ValueError("offset doit être >= 0")
        direction = "DESC" if desc else "ASC"
        return self.conn.execute(
            f"SELECT id, name, email FROM users ORDER BY {order_by} {direction}, id ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
