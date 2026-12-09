import cv2
import numpy as np

def _normalise(path, size=(64, 64)):
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"无法读取图片：{path}")
    _, bw = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    h, w = bw.shape
    scale = min((size[0]-8) / max(w, 1), (size[1]-8) / max(h, 1))
    nw, nh = max(1, int(w*scale)), max(1, int(h*scale))
    resized = cv2.resize(bw, (nw, nh), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((size[1], size[0]), dtype=np.uint8)
    canvas[(size[1]-nh)//2:(size[1]-nh)//2+nh,
           (size[0]-nw)//2:(size[0]-nw)//2+nw] = resized
    return canvas

def match_templates(query_path, templates, top_k=3):
    """返回图像模板候选；score 是相似度指标，不是校准后的概率。"""
    query = _normalise(query_path)
    results = []
    for item in templates:
        path = item["image_path"]
        try:
            template = _normalise(path)
            score = float(cv2.matchTemplate(query, template, cv2.TM_CCOEFF_NORMED)[0][0])
            results.append({"character": item["character"], "score": score, "image_path": path})
        except Exception:
            continue
    return sorted(results, key=lambda x: x["score"], reverse=True)[:max(1, int(top_k))]
