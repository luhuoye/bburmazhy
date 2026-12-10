"""PDF按指定DPI渲染为PNG，并保存坐标元数据。"""
import json
from pathlib import Path
import fitz

def render_pdf(pdf_path, output_dir, dpi=300, first_page=0, last_page=None):
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    if last_page is None:
        last_page = len(doc) - 1
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    results = []
    for index in range(first_page, min(last_page + 1, len(doc))):
        page = doc[index]
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        name = f"page_{index + 1:04d}.png"
        path = output_dir / name
        pix.save(path)
        meta = {
            "source_pdf": str(pdf_path), "page": index + 1,
            "dpi": dpi, "zoom": zoom,
            "page_rect": [page.rect.x0, page.rect.y0, page.rect.x1, page.rect.y1],
            "pixel_size": [pix.width, pix.height], "image": str(path)
        }
        (output_dir / f"page_{index + 1:04d}.meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        results.append(meta)
    doc.close()
    return results
