"""阶段A：使用 PyMuPDF 按高 DPI 渲染扫描 PDF 并保存页面元数据。"""
import json
from pathlib import Path
import fitz  # PyMuPDF


def render_pdf_to_images(
    pdf_path: str | Path,
    output_dir: str | Path,
    dpi: int = 300,
    start_page: int = 1,
    end_page: int | None = None,
) -> list[dict]:
    pdf_file = Path(pdf_path)
    out_dir = Path(output_dir)
    pages_dir = out_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(pdf_file))
    total_pages = len(doc)
    last_page = min(total_pages, end_page) if end_page else total_pages
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)

    pages_meta: list[dict] = []
    for page_num in range(start_page, last_page + 1):
        page = doc[page_num - 1]
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        img_name = f"page_{page_num:04d}.png"
        img_path = pages_dir / img_name
        pix.save(str(img_path))

        meta = {
            "page": page_num,
            "image_path": str(img_path.as_posix()),
            "dpi": dpi,
            "zoom": zoom,
            "width_px": pix.width,
            "height_px": pix.height,
            "pdf_rect": [page.rect.x0, page.rect.y0, page.rect.x1, page.rect.y1],
        }
        pages_meta.append(meta)

    meta_file = out_dir / "meta.json"
    meta_file.write_text(
        json.dumps(
            {
                "source_pdf": str(pdf_file.as_posix()),
                "total_pages": total_pages,
                "dpi": dpi,
                "pages": pages_meta,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    doc.close()
    return pages_meta
