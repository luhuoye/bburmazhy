from pathlib import Path
import fitz

def pdf_info(pdf_path):
    with fitz.open(str(pdf_path)) as doc:
        return {"page_count": len(doc), "metadata": doc.metadata or {}}

def render_page(pdf_path, page_index, output_path, dpi=300):
    """渲染指定页，所有后续框选坐标均以此 PNG 的像素坐标为准。"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with fitz.open(str(pdf_path)) as doc:
        page = doc.load_page(int(page_index))
        pix = page.get_pixmap(dpi=int(dpi), alpha=False)
        pix.save(str(output_path))
        return {
            "page_index": int(page_index), "dpi": int(dpi),
            "width_px": pix.width, "height_px": pix.height,
            "page_width_pt": float(page.rect.width),
            "page_height_pt": float(page.rect.height),
            "scale_x": pix.width / page.rect.width,
            "scale_y": pix.height / page.rect.height,
            "image_path": str(output_path)
        }
