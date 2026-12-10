"""将裁剪图保存到对应彝文字符目录，避免同名文件覆盖。"""
from pathlib import Path
import cv2
import re

def safe_char_folder(character):
    if len(character) != 1:
        raise ValueError("标签必须是单个Unicode字符")
    return f"{character}_U{ord(character):04X}"

def save_crop(image, bbox, character, output_root="data/crops/yi", prefix="sample"):
    x0, y0, x1, y1 = map(int, bbox)
    h, w = image.shape[:2]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        raise ValueError("裁剪框无效")
    folder = Path(output_root) / safe_char_folder(character)
    folder.mkdir(parents=True, exist_ok=True)
    index = 1
    while True:
        path = folder / f"{character}_{index:06d}.png"
        if not path.exists():
            break
        index += 1
    if not cv2.imwrite(str(path), image[y0:y1, x0:x1]):
        raise IOError(f"保存图片失败：{path}")
    return path
