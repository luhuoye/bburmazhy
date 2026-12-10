"""版面行检测接口。当前提供传统图像投影基线，不冒充OCR检测模型。"""
import cv2
import numpy as np
from core.image_preprocess import preprocess

def detect_lines(image, min_height=8, gap_tolerance=8):
    """用水平投影估计文字行；复杂双栏页面建议后续接入PP-OCR检测器。"""
    _, binary = preprocess(image)
    projection = (binary > 0).sum(axis=1)
    active = projection > max(2, int(binary.shape[1] * 0.002))
    spans, start = [], None
    for y, on in enumerate(active):
        if on and start is None:
            start = y
        elif not on and start is not None:
            if y - start >= min_height:
                spans.append([0, start, binary.shape[1], y])
            start = None
    if start is not None and len(active) - start >= min_height:
        spans.append([0, start, binary.shape[1], len(active)])
    # 合并垂直距离很近的行
    merged = []
    for box in spans:
        if merged and box[1] - merged[-1][3] <= gap_tolerance:
            merged[-1][3] = box[3]
        else:
            merged.append(box)
    return [{"line_id": i + 1, "bbox_px": b} for i, b in enumerate(merged)]

def detect_text_quadrilaterals(image):
    """保留给RapidOCR/PaddleOCR检测器的接口；未配置模型时明确报错。"""
    raise NotImplementedError("尚未配置文字检测模型；可先使用 detect_lines() 投影基线。")
