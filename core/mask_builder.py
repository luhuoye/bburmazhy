from pathlib import Path
import cv2
import numpy as np

def build_masked_page(image_path, approved_boxes, output_path, dilation=1, method="inpaint"):
    """仅使用人工审核通过的 bbox；坐标为原始页面 PNG 像素坐标。"""
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"无法读取页面：{image_path}")
    h, w = image.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    for box in approved_boxes:
        x0, y0, x1, y1 = map(int, box)
        x0, x1 = max(0, x0), min(w, x1)
        y0, y1 = max(0, y0), min(h, y1)
        if x1 > x0 and y1 > y0:
            mask[y0:y1, x0:x1] = 255
    if dilation:
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=int(dilation))
    if method == "inpaint":
        result = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
    elif method == "white":
        result = image.copy()
        result[mask > 0] = (255, 255, 255)
    else:
        raise ValueError("method 必须为 inpaint 或 white")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(output_path), result):
        raise OSError("掩膜图片保存失败")
    return str(output_path)
