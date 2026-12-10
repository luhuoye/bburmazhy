"""样本图片导入、归档和登记。"""
from pathlib import Path
import shutil
from core.crop_namer import safe_char_folder
from core.database import Database

def add_sample_file(source, character, db=None, root="data/crops/yi"):
    source = Path(source)
    folder = Path(root) / safe_char_folder(character)
    folder.mkdir(parents=True, exist_ok=True)
    i = 1
    while (folder / f"{character}_{i:06d}{source.suffix.lower()}").exists():
        i += 1
    target = folder / f"{character}_{i:06d}{source.suffix.lower()}"
    shutil.copy2(source, target)
    own_db = db is None
    db = db or Database()
    db.add_sample(character, target, source_path=source)
    if own_db:
        db.close()
    return target
