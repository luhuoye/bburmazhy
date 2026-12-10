"""SQLite 数据库：字符、样本和审核记录。"""
import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS characters (
    character TEXT PRIMARY KEY,
    codepoint TEXT NOT NULL,
    is_radical INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    character TEXT NOT NULL REFERENCES characters(character),
    image_path TEXT NOT NULL UNIQUE,
    source_path TEXT,
    page INTEGER,
    bbox_json TEXT,
    reviewed INTEGER NOT NULL DEFAULT 0,
    score REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS review_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_path TEXT NOT NULL,
    predicted_text TEXT,
    score REAL,
    status TEXT NOT NULL DEFAULT 'pending'
);
"""

class Database:
    def __init__(self, path="data/database/bburmazhy.sqlite3"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def seed_characters(self, characters, radicals=()):
        with self.conn:
            self.conn.executemany(
                "INSERT OR IGNORE INTO characters(character,codepoint,is_radical) VALUES(?,?,?)",
                [(c, f"U+{ord(c):04X}", int(c in radicals)) for c in characters]
            )

    def add_sample(self, character, image_path, source_path=None, page=None,
                   bbox_json=None, reviewed=False, score=None):
        with self.conn:
            self.conn.execute(
                """INSERT OR IGNORE INTO samples
                (character,image_path,source_path,page,bbox_json,reviewed,score)
                VALUES(?,?,?,?,?,?,?)""",
                (character, str(image_path), source_path, page, bbox_json,
                 int(reviewed), score)
            )

    def list_samples(self, character=None):
        cur = self.conn.cursor()
        if character:
            cur.execute("SELECT * FROM samples WHERE character=? ORDER BY id", (character,))
        else:
            cur.execute("SELECT * FROM samples ORDER BY character,id")
        return cur.fetchall()

    def close(self):
        self.conn.close()
