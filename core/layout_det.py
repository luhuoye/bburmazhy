# -*- coding: utf-8 -*-
"""阶段B：版面文本行检测与行聚类（RapidOCR/PaddleOCR det 优先，失败自动回退 OpenCV 投影与连通域检测）。"""
from pathlib import Path
from typing import List, Dict, Any
import cv2


def _fallback_opencv_line_boxes(image_path: Path) -> List[Dict[str, Any]]:
    """离线回退：基于灰度化、二值化与水平投影/连通域提取文本行候选框。"""
    img = cv2.imread(str(image_path))
    if img is None:
        return []
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 3))
    dilated = cv2.dilate(binary, kernel, iterations=1)
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    boxes = []
    h_img, w_img = gray.shape
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        if w < 12 or h < 10 or h > h_img * 0.4:
            continue
        x0, y0 = max(0, x - 2), max(0, y - 2)
        x1, y1 = min(w_img, x + w + 2), min(h_img, y + h + 2)
        boxes.append({
            "poly": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]],
            "bbox_px": [x0, y0, x1, y1],
            "score": 0.75,
        })
    return boxes


def detect_text_lines(image_path: str | Path, y_tol: float = 18.0) -> List[Dict[str, Any]]:
    """检测文本行四边形框并按 y 坐标聚类分配 line_id。"""
    p = Path(image_path)
    raw_items: List[Dict[str, Any]] = []

    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore
        engine = RapidOCR()
        img = cv2.imread(str(p))
        det_res, _ = engine(img, use_det=True, use_cls=False, use_rec=False)
        if det_res:
            for item in det_res:
                poly = item[0]
                score = float(item[1]) if len(item) > 1 and item[1] is not None else 0.85
                xs = [pt[0] for pt in poly]
                ys = [pt[1] for pt in poly]
                x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
                raw_items.append({
                    "poly": poly,
                    "bbox_px": [x0, y0, x1, y1],
                    "score": score,
                })
    except Exception:
        raw_items = []

    if not raw_items:
        raw_items = _fallback_opencv_line_boxes(p)

    raw_items.sort(key=lambda b: ((b["bbox_px"][1] + b["bbox_px"][3]) * 0.5, b["bbox_px"][0]))
    lines: List[List[Dict[str, Any]]] = []
    line_centers_y: List[float] = []

    for box in raw_items:
        cy = (box["bbox_px"][1] + box["bbox_px"][3]) * 0.5
        matched_idx = -1
        for idx, lcy in enumerate(line_centers_y):
            if abs(cy - lcy) <= y_tol:
                matched_idx = idx
                break
        if matched_idx >= 0:
            lines[matched_idx].append(box)
            line_centers_y[matched_idx] = (
                line_centers_y[matched_idx] * (len(lines[matched_idx]) - 1) + cy
            ) / len(lines[matched_idx])
        else:
            lines.append([box])
            line_centers_y.append(cy)

    clustered: List[Dict[str, Any]] = []
    for line_no, group in enumerate(lines, start=1):
        group.sort(key=lambda b: b["bbox_px"][0])
        line_id = f"L{line_no:04d}"
        for tok_no, box in enumerate(group, start=1):
            clustered.append({
                "line_id": line_id,
                "token_id": f"T{tok_no:03d}",
                "bbox_px": box["bbox_px"],
                "poly": box["poly"],
                "det_score": box["score"],
            })
    return clustered


def extract_single_yi_char_crops(
    image_path: str | Path,
    char_label: str,
    out_dir: str | Path,
    min_area: int = 80,
) -> List[Path]:
    """对单幅凉山彝文图片进行灰度化、二值化、去噪与连通域分割，裁剪单个彝文字并以该字命名。"""
    img = cv2.imread(str(image_path))
    if img is None:
        return []
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    denoised = cv2.GaussianBlur(gray, (3, 3), 0)
    _, binary = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    saved_paths: List[Path] = []
    h_img, w_img = gray.shape
    seq = 1
    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]
        if area < min_area or w < 6 or h < 6:
            continue
        if w > w_img * 0.95 and h > h_img * 0.95:
            continue
        pad = 4
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(w_img, x + w + pad), min(h_img, y + h + pad)
        crop_img = img[y0:y1, x0:x1]
        fname = f"{char_label}_{seq:03d}.png" if seq > 1 else f"{char_label}.png"
        fpath = out / fname
        cv2.imwrite(str(fpath), crop_img)
        saved_paths.append(fpath)
        seq += 1
    return saved_paths
