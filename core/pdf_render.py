# -*- coding: utf-8 -*-
"""阶段A：PDF/图像导入与渲染（PyMuPDF 300 DPI），输出 page_XXXX.png + meta.json。"""
import json
from pathlib import Path
from typing import List, Dict
import cv2
import fitz  # PyMuPDF


def import_source_to_pages(input_path: str | Path, out_dir: str | Path, dpi: int = 300) -> List[Dict]:
    """导入 PDF 或 PNG/JPG/TIF 图像，统一渲染/转换为 page_XXXX.png 与 meta.json。"""
    src = Path(input_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    if not src.exists():
        raise FileNotFoundError(f"输入文件不存在: {src}")

    suffix = src.suffix.lower()
    records: List[Dict] = []

    if suffix == ".pdf":
        doc = fitz.open(str(src))
        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            png_name = f"page_{i:04d}.png"
            png_path = out / png_name
            pix.save(str(png_path))

            meta = {
                "page": i,
                "source_file": src.name,
                "dpi": dpi,
                "zoom": zoom,
                "page_rect": [page.rect.x0, page.rect.y0, page.rect.x1, page.rect.y1],
                "image_size": [pix.width, pix.height],
                "image_path": str(png_path),
            }
            meta_path = out / f"page_{i:04d}.meta.json"
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            records.append(meta)
        doc.close()
    elif suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}:
        img = cv2.imread(str(src))
        if img is None:
            raise ValueError(f"无法读取图像文件: {src}")
        h, w = img.shape[:2]
        png_path = out / "page_0001.png"
        cv2.imwrite(str(png_path), img)
        meta = {
            "page": 1,
            "source_file": src.name,
            "dpi": dpi,
            "zoom": dpi / 72.0,
            "page_rect": [0.0, 0.0, float(w), float(h)],
            "image_size": [w, h],
            "image_path": str(png_path),
        }
        meta_path = out / "page_0001.meta.json"
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        records.append(meta)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}")

    return records
