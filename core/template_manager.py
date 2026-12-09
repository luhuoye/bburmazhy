from pathlib import Path
import sqlite3

class TemplateManager:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS yi_templates(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                character TEXT NOT NULL,
                codepoint TEXT NOT NULL,
                image_path TEXT NOT NULL UNIQUE,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )""")

    def add(self, character, image_path):
        if not character:
            raise ValueError("彝文字符不能为空")
        path = str(Path(image_path).resolve())
        codes = " ".join(f"U+{ord(c):04X}" for c in character)
        with sqlite3.connect(self.db_path) as con:
            con.execute("INSERT OR IGNORE INTO yi_templates(character,codepoint,image_path) VALUES(?,?,?)",
                        (character, codes, path))

    def all(self):
        with sqlite3.connect(self.db_path) as con:
            rows = con.execute("SELECT character,image_path FROM yi_templates ORDER BY character").fetchall()
        return [{"character": c, "image_path": p} for c, p in rows]
