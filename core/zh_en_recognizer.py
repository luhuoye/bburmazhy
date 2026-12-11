# -*- coding: utf-8 -*-
"""阶段E：中文/英文/数字补识别（chi_sim+eng），仅输入已掩膜的 masked_page.png。"""
from pathlib import Path
from typing import List, Dict, Any
import cv2


def recognize_zh_en_on_masked(page_num: int, masked_image_path: str | Path) -> List[Dict[str, Any]]:
    """对掩膜后的页面图像执行中文+英文+数字 OCR，输出 {page, bbox_px, text, score}。"""
    p = Path(masked_image_path)
    img = cv2.imread(str(p))
    if img is None:
        return []

    items: List[Dict[str, Any]] = []

    try:
        import pytesseract  # type: ignore
        data = pytesseract.image_to_data(
            img,
            lang="chi_sim+eng",
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
        )
        n = len(data.get("text", []))
        for i in range(n):
            txt = (data["text"][i] or "").strip()
            if not txt:
                continue
            conf_raw = float(data["conf"][i]) if str(data["conf"][i]).replace(".", "", 1).isdigit() else 0.0
            score = max(0.0, min(1.0, conf_raw / 100.0))
            x = int(data["left"][i])
            y = int(data["top"][i])
            w = int(data["width"][i])
            h = int(data["height"][i])
            items.append({
                "page": page_num,
                "bbox_px": [x, y, x + w, y + h],
                "text": txt,
                "score": round(score, 4),
            })
        if items:
            return items
    except Exception:
        pass

    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore
        engine = RapidOCR()
        ocr_res, _ = engine(img)
        if ocr_res:
            for entry in ocr_res:
                poly, txt, sc = entry[0], str(entry[1]).strip(), float(entry[2])
                if not txt:
                    continue
                xs = [pt[0] for pt in poly]
                ys = [pt[1] for pt in poly]
                items.append({
                    "page": page_num,
                    "bbox_px": [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))],
                    "text": txt,
                    "score": round(sc, 4),
                })
    except Exception:
        pass

    return items
