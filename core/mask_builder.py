"""阶段D：坐标级背景掩膜构建（安全外扩 + 周缘背景中位数填充 / OpenCV Inpaint）。"""
from pathlib import Path
import cv2
import numpy as np


def build_masked_page(
    page_image_path: str | Path,
    yi_bboxes: list[list[int]],
    output_path: str | Path,
    pad_px: int = 2,
    method: str = "border_median",
) -> Path:
    """
    针对审核后的凉山彝文像素框执行坐标级掩膜填充，确保后续中文/英文 OCR 不会误识彝文残影。
    :param method: "border_median"（推荐，取框外缘背景像素中位数填充，无模糊拖影）或 "inpaint"（cv2.inpaint TELEA）
    """
    img = cv2.imread(str(page_image_path))
    if img is None:
        raise FileNotFoundError(f"无法读取原页图像: {page_image_path}")

    h, w = img.shape[:2]
    masked = img.copy()
    inpaint_mask = np.zeros((h, w), dtype=np.uint8)

    for box in yi_bboxes:
        if len(box) != 4:
            continue
        x0 = max(0, int(box[0]) - pad_px)
        y0 = max(0, int(box[1]) - pad_px)
        x1 = min(w, int(box[2]) + pad_px)
        y1 = min(h, int(box[3]) + pad_px)
        if x1 <= x0 or y1 <= y0:
            continue

        if method == "inpaint":
            inpaint_mask[y0:y1, x0:x1] = 255
        else:
            fill_color = _estimate_local_background(img, x0, y0, x1, y1, ring=4)
            masked[y0:y1, x0:x1] = fill_color

    if method == "inpaint" and np.any(inpaint_mask):
        masked = cv2.inpaint(masked, inpaint_mask, inpaintRadius=3, flags=cv2.INPAINT_TELEA)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), masked)
    return out


def _estimate_local_background(
    img: np.ndarray,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    ring: int = 4,
) -> np.ndarray:
    """采集 bbox 四周外环亮像素（纸张底色）中位数，避免吃到邻近文字黑像素。"""
    h, w = img.shape[:2]
    rx0, ry0 = max(0, x0 - ring), max(0, y0 - ring)
    rx1, ry1 = min(w, x1 + ring), min(h, y1 + ring)

    patch = img[ry0:ry1, rx0:rx1]
    mask = np.ones(patch.shape[:2], dtype=bool)
    mask[(y0 - ry0):(y1 - ry0), (x0 - rx0):(x1 - rx0)] = False
    ring_pixels = patch[mask]

    if ring_pixels.size == 0:
        return np.array([255, 255, 255], dtype=np.uint8)

    # 过滤较暗的邻近笔画像素，取较亮的 60% 像素中位数作为纸张底色
    luminance = ring_pixels.mean(axis=1)
    thresh = np.percentile(luminance, 40)
    paper_pixels = ring_pixels[luminance >= thresh]
    if paper_pixels.size == 0:
        paper_pixels = ring_pixels
    return np.median(paper_pixels, axis=0).astype(np.uint8)
