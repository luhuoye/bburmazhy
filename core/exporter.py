"""CSV、JSON和可检索双层PDF导出。"""
import csv, json
from pathlib import Path
import fitz

def export_json(data, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def export_csv(lines, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "yi_word", "en_tag", "zh_meaning", "num", "page", "line_id", "confidence"])
        writer.writeheader()
        for line in lines:
            vals = {"yi_word": "", "en_tag": "", "zh_meaning": "", "num": "",
                    "page": line.get("page"), "line_id": line.get("line_id"),
                    "confidence": ""}
            for item in line.get("items", []):
                key = {"yi":"yi_word", "en":"en_tag", "zh":"zh_meaning", "num":"num"}.get(item["type"])
                if key:
                    vals[key] += item["text"]
            scores = [x.get("score", 0) for x in line.get("items", [])]
            vals["confidence"] = sum(scores)/len(scores) if scores else 0
            writer.writerow(vals)

def export_searchable_pdf(source_pdf, merged_pages, output_pdf):
    """在原PDF页面按像素坐标换算后写入隐藏文本层；坐标需与渲染DPI一致。"""
    doc = fitz.open(source_pdf)
    for page_index, lines in merged_pages.items():
        page = doc[int(page_index)]
        scale_x = page.rect.width / float(lines.get("pixel_width", page.rect.width))
        scale_y = page.rect.height / float(lines.get("pixel_height", page.rect.height))
        for line in lines.get("lines", []):
            for item in line.get("items", []):
                x0,y0,x1,y1 = item["bbox_px"]
                rect = fitz.Rect(x0*scale_x, y0*scale_y, x1*scale_x, y1*scale_y)
                page.insert_textbox(rect, item["text"], fontsize=max(5, rect.height*0.8),
                                    render_mode=3, fontname="china-s")
    doc.save(output_pdf, garbage=4, deflate=True)
    doc.close()
