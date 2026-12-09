"""阶段F：导出结构化 CSV、双层可检索 PDF（隐藏文本层 render_mode=3）与质检报告。"""
import csv
import json
from pathlib import Path
import fitz  # PyMuPDF


def export_csv(merged_pages: list[dict], csv_path: str | Path) -> Path:
    out = Path(csv_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["yi_word", "en_tag", "zh_meaning", "num", "page", "line_id", "confidence", "line_text"]

    with out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for line in merged_pages:
            items = line.get("items", [])
            yi_word = " ".join(i["text"] for i in items if i["type"] == "yi")
            en_tag = " ".join(i["text"] for i in items if i["type"] == "en")
            zh_meaning = "".join(i["text"] for i in items if i["type"] == "zh")
            num_str = " ".join(i["text"] for i in items if i["type"] == "num")
            scores = [float(i.get("score", 0.0)) for i in items]
            avg_conf = round(sum(scores) / len(scores), 4) if scores else 0.0

            writer.writerow(
                {
                    "yi_word": yi_word,
                    "en_tag": en_tag,
                    "zh_meaning": zh_meaning,
                    "num": num_str,
                    "page": line["page"],
                    "line_id": line["line_id"],
                    "confidence": avg_conf,
                    "line_text": line.get("line_text", ""),
                }
            )
    return out


def export_searchable_pdf(
    source_pdf: str | Path,
    meta_data: dict,
    merged_by_page: dict[int, list[dict]],
    output_pdf: str | Path,
) -> Path:
    """在原始扫描 PDF 对应坐标处写入不可见文本层（render_mode=3），实现双层可检索 PDF。"""
    doc = fitz.open(str(source_pdf))
    zoom = float(meta_data.get("dpi", 300)) / 72.0

    for page_num, lines in merged_by_page.items():
        if page_num < 1 or page_num > len(doc):
            continue
        page = doc[page_num - 1]
        for line in lines:
            for item in line.get("items", []):
                text = item.get("text", "").strip()
                if not text:
                    continue
                x0, y0, x1, y1 = item["bbox_px"]
                pdf_x0 = x0 / zoom
                pdf_y1 = y1 / zoom
                fontsize = max(5.0, (y1 - y0) / zoom * 0.85)
                page.insert_text(
                    fitz.Point(pdf_x0, pdf_y1),
                    text,
                    fontsize=fontsize,
                    render_mode=3,  # 不可见叠加文本层
                )

    out = Path(output_pdf)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out), garbage=4, deflate=True)
    doc.close()
    return out


def export_audit_report(merged_pages: list[dict], report_path: str | Path, low_score_thresh: float = 0.85) -> Path:
    low_yi = []
    ambiguous_en = []
    for line in merged_pages:
        for it in line.get("items", []):
            if it["type"] == "yi" and (it.get("score", 0.0) < low_score_thresh or it.get("text") == "unknown"):
                low_yi.append({"page": line["page"], "line_id": line["line_id"], **it})
            if it["type"] == "en" and it.get("text", "").lower() in {"v", "i", "l", "o"}:
                ambiguous_en.append({"page": line["page"], "line_id": line["line_id"], **it})

    out = Path(report_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "low_confidence_yi_count": len(low_yi),
                "low_confidence_yi_items": low_yi,
                "ambiguous_en_count": len(ambiguous_en),
                "ambiguous_en_items": ambiguous_en,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return out
