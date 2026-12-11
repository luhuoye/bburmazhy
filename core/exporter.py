# -*- coding: utf-8 -*-
"""阶段G：导出 CSV、可检索双层 PDF（PyMuPDF TextWriter + render_mode=3）与审核报告。"""
import csv
import json
from pathlib import Path
from typing import List, Dict, Any
import fitz


def export_entries_csv(merged_pages: List[Dict[str, Any]], csv_path: str | Path) -> Path:
    """导出词条 CSV：yi_word, en_tag, zh_meaning, num, page, line_id, confidence。"""
    out = Path(csv_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["yi_word", "en_tag", "zh_meaning", "num", "page", "line_id", "confidence"]
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for page_obj in merged_pages:
            page_no = page_obj.get("page", 1)
            for line_obj in page_obj.get("lines", []):
                line_id = line_obj.get("line_id", "")
                yi_parts: List[str] = []
                en_parts: List[str] = []
                zh_parts: List[str] = []
                num_parts: List[str] = []
                scores: List[float] = []

                for it in line_obj.get("items", []):
                    t = it.get("type", "")
                    txt = (it.get("text") or "").strip()
                    if not txt:
                        continue
                    scores.append(float(it.get("score", 0.0)))
                    if t == "yi":
                        yi_parts.append(txt)
                    elif t == "en":
                        en_parts.append(txt)
                    elif t == "zh":
                        zh_parts.append(txt)
                    elif t == "num":
                        num_parts.append(txt)

                if any([yi_parts, en_parts, zh_parts, num_parts]):
                    avg_conf = round(sum(scores) / len(scores), 4) if scores else 0.0
                    writer.writerow({
                        "yi_word": "".join(yi_parts),
                        "en_tag": " ".join(en_parts),
                        "zh_meaning": "".join(zh_parts),
                        "num": " ".join(num_parts),
                        "page": page_no,
                        "line_id": line_id,
                        "confidence": avg_conf,
                    })
    return out


def export_searchable_pdf(
    page_metas: List[Dict[str, Any]],
    merged_pages: List[Dict[str, Any]],
    output_pdf_path: str | Path,
) -> Path:
    """使用 PyMuPDF TextWriter + render_mode=3 按坐标写入隐藏文本层，生成可检索双层 PDF。"""
    out = Path(output_pdf_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()

    merged_by_page = {int(p.get("page", idx + 1)): p for idx, p in enumerate(merged_pages)}

    for idx, meta in enumerate(page_metas):
        page_no = int(meta.get("page", idx + 1))
        img_w, img_h = meta.get("image_size", [1200, 1600])
        rect_coords = meta.get("page_rect", [0.0, 0.0, float(img_w), float(img_h)])
        pdf_w = max(1.0, float(rect_coords[2]) - float(rect_coords[0]))
        pdf_h = max(1.0, float(rect_coords[3]) - float(rect_coords[1]))

        page = doc.new_page(width=pdf_w, height=pdf_h)
        img_path = meta.get("image_path", "")
        if img_path and Path(img_path).exists():
            page.insert_image(page.rect, filename=img_path)

        sx = pdf_w / max(1.0, float(img_w))
        sy = pdf_h / max(1.0, float(img_h))

        tw = fitz.TextWriter(page.rect)
        font = fitz.Font("china-s")
        m_page = merged_by_page.get(page_no, {})

        for line_obj in m_page.get("lines", []):
            for it in line_obj.get("items", []):
                txt = (it.get("text") or "").strip()
                bbox = it.get("bbox_px")
                if not txt or not bbox or len(bbox) != 4:
                    continue
                x0, y0, x1, y1 = bbox
                px0 = x0 * sx
                py1 = y1 * sy
                font_size = max(4.0, (y1 - y0) * sy * 0.85)
                try:
                    tw.append(fitz.Point(px0, py1), txt, font=font, fontsize=font_size)
                except Exception:
                    pass

        tw.write_text(page, render_mode=3)

    doc.save(str(out))
    doc.close()
    return out


def export_audit_report(
    yi_tokens: List[Dict[str, Any]],
    merged_pages: List[Dict[str, Any]],
    report_path: str | Path,
    low_conf_threshold: float = 0.85,
) -> Path:
    """导出审核报告：低分彝文 token 列表与英文歧义 token（如 v/V 与彝文形近）列表。"""
    low_conf_yi = [
        t for t in yi_tokens
        if float(t.get("score", 0.0)) < low_conf_threshold or t.get("yi_text") == "unknown"
    ]
    ambiguous_en: List[Dict[str, Any]] = []
    for p_obj in merged_pages:
        p_no = p_obj.get("page", 1)
        for l_obj in p_obj.get("lines", []):
            lid = l_obj.get("line_id", "")
            for it in l_obj.get("items", []):
                if it.get("type") == "en" and it.get("text", "").strip() in {"v", "V", "l", "I", "o", "O"}:
                    ambiguous_en.append({
                        "page": p_no,
                        "line_id": lid,
                        "text": it.get("text"),
                        "bbox_px": it.get("bbox_px"),
                        "score": it.get("score"),
                        "note": "单字母英文/形近字符，建议核对是否与彝文或词性标记混淆",
                    })

    report = {
        "low_conf_yi_count": len(low_conf_yi),
        "low_conf_yi_tokens": low_conf_yi,
        "ambiguous_en_count": len(ambiguous_en),
        "ambiguous_en_tokens": ambiguous_en,
    }
    out = Path(report_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return out
