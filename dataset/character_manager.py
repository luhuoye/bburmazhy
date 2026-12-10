"""1165主体字符与64部首辅助字符管理。"""
from core.characters import iter_main_characters, iter_radicals
from core.database import Database

def initialize_library(db_path="data/database/bburmazhy.sqlite3"):
    db = Database(db_path)
    main = list(iter_main_characters())
    radicals = list(iter_radicals())
    db.seed_characters(main, radicals)
    return db, main, radicals
