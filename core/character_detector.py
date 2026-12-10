"""基于连通域的单字候选框；扫描粘连字符需人工调整。"""
import cv2
from core.image_preprocess import preprocess

def detect_characters(image, line_bbox=None, min_area=8):
    _, binary = preprocess(image)
    if line_bbox:
        x0, y0, x1, y1 = map(int, line_bbox)
        binary = binary[y0:y1, x0:x1]
        offset = (x0, y0)
    else:
        offset = (0, 0)
    count, labels, stats, centroids = cv2.connectedComponentsWithStats(binary, 8)
    boxes = []
    for x, y, w, h, area in stats[1:]:
        if area >= min_area:
            boxes.append([int(x + offset[0]), int(y + offset[1]),
                          int(x + w + offset[0]), int(y + h + offset[1])])
    boxes.sort(key=lambda b: (b[1], b[0]))
    return boxes
