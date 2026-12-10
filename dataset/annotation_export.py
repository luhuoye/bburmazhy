"""导出训练标签：每行一条 图片路径<TAB>字符。"""
from pathlib import Path
from core.database import Database

def export_labels(path="data/annotations/labels.txt", db_path="data/database/bburmazhy.sqlite3"):
    db = Database(db_path)
    rows = db.list_samples()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            # 仅导出已人工审核的样本，避免错误标签污染训练集
            if row[6]:
                f.write(f"{row[2]}\\t{row[1]}\\n")
    db.close()
    return len(rows)
