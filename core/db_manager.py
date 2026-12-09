from pathlib import Path
import sqlite3

class Database:
    def __init__(self, path="projects/bburmazhy.sqlite"):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.executescript("""
            CREATE TABLE IF NOT EXISTS projects(
              id INTEGER PRIMARY KEY, pdf_path TEXT NOT NULL,
              dpi INTEGER NOT NULL DEFAULT 300, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS crops(
              id INTEGER PRIMARY KEY, page_index INTEGER, character TEXT,
              bbox_json TEXT, image_path TEXT, approved INTEGER DEFAULT 0);
            """)
