"""统一读取PDF页图和普通图片。"""
from pathlib import Path
from PIL import Image

SUPPORTED = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

def load_image(path):
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED:
        raise ValueError(f"不支持的图片格式：{path.suffix}")
    return Image.open(path).convert("RGB")
