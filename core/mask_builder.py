# -*- coding: utf-8 -*-
"""阶段E：坐标级彝文掩膜构建（bbox 膨胀 1-2px + 局部背景均值 / cv2.inpaint 填充）。"""
from pathlib import Path
from typing import List, Dict, Any
import cv2
import numpy as np


def build_masked_page(
    page_image_path: str | Path,
    yi_tokens: List[Dict[str, Any]],
    output_path: str | Path,
    dilate_px: int = 2,
    method: str = "hybrid",
) -> Path:
    """
    基于审核后的彝文 bbox 构建坐标掩膜，填充原页彝文区域生成 masked_page.png。
    - dilate_px: 建议 1~2px，防止笔画边缘残留被中文路误识别
    - method: "mean"（局部背景均值填充）、"inpaint"（cv2.inpaint 修复）、"hybrid"（先局部背景均值打底再 cv2.inpaint 平滑）
    """
    dilate_px = max(1, min(2, int(dilate_px)))
    img = cv2.imread(str(page_image_path))
    if img is None:
        raise FileNotFoundError(f"无法读取原页图像: {page_image_path}")

    h, w = img.shape[:2]
    masked = img.copy()
    mask_u8 = np.zeros((h, w), dtype=np.uint8)

    for tok in yi_tokens:
        bbox = tok.get("bbox_px")
        if not bbox or len(bbox) != 4:
            continue
        x0, y0, x1, y1 = [int(v) for v in bbox]
        dx0 = max(0, x0 - dilate_px)
        dy0 = max(0, y0 - dilate_px)
        dx1 = min(w, x1 + dilate_px)
        dy1 = min(h, y1 + dilate_px)
        if dx1 <= dx0 or dy1 <= dy0:
            continue

        mask_u8[dy0:dy1, dx0:dx1] = 255

        if method in ("mean", "hybrid"):
            ring = 6
            rx0, ry0 = max(0, dx0 - ring), max(0, dy0 - ring)
            rx1, ry1 = min(w, dx1 + ring), min(h, dy1 + ring)
            patch = img[ry0:ry1, rx0:rx1]
            ring_mask = np.ones((ry1 - ry0, rx1 - rx0), dtype=bool)
            ring_mask[(dy0 - ry0):(dy1 - ry0), (dx0 - rx0):(dx1 - rx0)] = False
            bg_pixels = patch[ring_mask]
            if bg_pixels.size > 0:
                bg_color = np.median(bg_pixels, axis=0).astype(np.uint8)
            else:
                bg_color = np.array([255, 255, 255], dtype=np.uint8)
            masked[dy0:dy1, dx0:dx1] = bg_color

    if method in ("inpaint", "hybrid") and np.any(mask_u8 > 0):
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        dilated_mask = cv2.dilate(mask_u8, kernel, iterations=1)
        masked = cv2.inpaint(masked, dilated_mask, inpaintRadius=3, flags=cv2.INPAINT_TELEA)

    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_p), masked)
    return out_p
