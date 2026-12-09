def clamp_bbox(bbox, width, height):
    x0, y0, x1, y1 = map(int, bbox)
    x0, x1 = sorted((max(0, min(width, x0)), max(0, min(width, x1))))
    y0, y1 = sorted((max(0, min(height, y0)), max(0, min(height, y1))))
    if x1 <= x0 or y1 <= y0:
        raise ValueError("坐标框宽度和高度必须大于 0")
    return [x0, y0, x1, y1]

def pixel_to_pdf_bbox(bbox_px, scale_x, scale_y):
    x0, y0, x1, y1 = bbox_px
    return [x0 / scale_x, y0 / scale_y, x1 / scale_x, y1 / scale_y]
