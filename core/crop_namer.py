"""阶段B：彝文候选区域裁切与按识别/审核结果动态重命名工具。"""
import re
from pathlib import Path
import cv2
import numpy as np


INVALID_FILENAME_CHARS = re.compile(r'[\\/:*?"<>|\s]+')


def sanitize_yi_filename(yi_text: str) -> str:
    cleaned = INVALID_FILENAME_CHARS.sub("", yi_text.strip())
    return cleaned if cleaned else "unknown"


def extract_yi_candidate_boxes(line_img: np.ndarray, line_bbox: list[int]) -> list[list[int]]:
    """
    词典词条通常以凉山彝文词头起步（行首区域），且彝文音节字块呈近似方块状。
    利用垂直投影连通域切分出词条行中的彝文候选框（返回全页坐标）。
    """
    lx0, ly0, lx1, ly1 = line_bbox
    gray = cv2.cvtColor(line_img, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # 水平方向适度膨胀把同一彝文词头的音节连成词块，但不跨越较大空格
    line_h = max(12, ly1 - ly0)
    gap_kernel_w = max(6, int(line_h * 0.42))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (gap_kernel_w, 3))
    merged = cv2.dilate(binary, kernel, iterations=1)

    contours, _ = cv2.findContours(merged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cand_boxes: list[list[int]] = []
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        if w < 10 or h < int(line_h * 0.45):
            continue
        # 词头彝文主要位于行前半段或独立方块音节组
        cand_boxes.append([lx0 + x, ly0 + y, lx0 + x + w, ly0 + y + h])

    cand_boxes.sort(key=lambda b: b[0])
    # 词典词条默认取首个高概率彝文词头块（支持后续扩充多段彝文）
    return cand_boxes[:2] if cand_boxes else []


def save_crop_image(
    page_img: np.ndarray,
    bbox_px: list[int],
    crops_dir: Path,
    page: int,
    line_id: int,
    token_id: int,
    yi_text: str = "temp",
) -> Path:
    crops_dir.mkdir(parents=True, exist_ok=True)
    x0, y0, x1, y1 = bbox_px
    crop = page_img[max(0, y0):max(1, y1), max(0, x0):max(1, x1)]
    safe_name = sanitize_yi_filename(yi_text)
    filename = f"page{page:04d}_line{line_id:03d}_token{token_id:02d}_{safe_name}.png"
    target = crops_dir / filename
    # Windows 中文/彝文 Unicode 路径安全写入
    ok, buf = cv2.imencode(".png", crop)
    if ok:
        target.write_bytes(buf.tobytes())
    return target


def rename_crop_with_yi_text(old_path: str | Path, yi_text: str) -> Path:
    src = Path(old_path)
    if not src.exists():
        return src
    stem_parts = src.stem.split("_")
    prefix = "_".join(stem_parts[:3]) if len(stem_parts) >= 3 else src.stem
    safe_name = sanitize_yi_filename(yi_text)
    dst = src.with_name(f"{prefix}_{safe_name}{src.suffix}")
    if dst != src:
        if dst.exists():
            dst.unlink()
        src.rename(dst)
    return dst
