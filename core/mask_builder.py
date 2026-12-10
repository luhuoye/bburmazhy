"""按已审核彝文bbox建立坐标级掩膜，并使用局部修复填充。"""
import cv2
import numpy as np

def build_masked_image(image, yi_boxes, dilation=2, method="inpaint"):
    if image is None:
        raise ValueError("输入图像为空")
    h, w = image.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    for box in yi_boxes:
        x0, y0, x1, y1 = map(int, box)
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(w, x1), min(h, y1)
        if x1 > x0 and y1 > y0:
            cv2.rectangle(mask, (x0, y0), (x1 - 1, y1 - 1), 255, -1)
    if dilation > 0:
        kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (2 * dilation + 1, 2 * dilation + 1))
        mask = cv2.dilate(mask, kernel)
    if method == "inpaint":
        result = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
    elif method == "mean":
        result = image.copy()
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
        for y in range(h):
            xs = np.where(mask[y] > 0)[0]
            if xs.size:
                left, right = max(0, int(xs.min()) - 5), min(w, int(xs.max()) + 6)
                region = image[y, left:right]
                valid = mask[y, left:right] == 0
                if valid.any():
                    fill = np.mean(region[valid], axis=0).astype(np.uint8)
                else:
                    fill = np.array(255, dtype=np.uint8)
                result[y, xs] = fill
    else:
        raise ValueError("method仅支持 inpaint 或 mean")
    return result, mask
