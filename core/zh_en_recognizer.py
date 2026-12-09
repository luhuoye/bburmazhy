"""阶段D：读取掩膜后的页面图像，识别中文释义、英文词性与数字序号。"""
from pathlib import Path
import cv2

try:
    import pytesseract
except ImportError:
    pytesseract = None

try:
    from rapidocr_onnxruntime import RapidOCR
except ImportError:
    RapidOCR = None


class ZhEnRecognizer:
    """支持 RapidOCR (ONNX) 或 Tesseract (chi_sim+eng) 识别 masked_page.png。"""

    def __init__(self, backend: str = "auto"):
        self.backend = backend
        self.rapid = RapidOCR() if (backend in ("auto", "rapidocr") and RapidOCR) else None

    def recognize_masked_page(self, masked_image_path: str | Path, page_num: int) -> list[dict]:
        img = cv2.imread(str(masked_image_path))
        if img is None:
            raise FileNotFoundError(f"无法读取掩膜图: {masked_image_path}")

        if self.rapid is not None and self.backend != "tesseract":
            return self._run_rapidocr(img, page_num)
        if pytesseract is not None:
            return self._run_tesseract(img, page_num)
        return []

    def _run_rapidocr(self, img, page_num: int) -> list[dict]:
        result, _ = self.rapid(img)
        items: list[dict] = []
        if not result:
            return items
        for quad, text, score in result:
            xs = [int(p[0]) for p in quad]
            ys = [int(p[1]) for p in quad]
            items.append(
                {
                    "page": page_num,
                    "bbox_px": [min(xs), min(ys), max(xs), max(ys)],
                    "text": text.strip(),
                    "score": float(score),
                }
            )
        return items

    def _run_tesseract(self, img, page_num: int) -> list[dict]:
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        data = pytesseract.image_to_data(rgb, lang="chi_sim+eng", output_type=pytesseract.Output.DICT)
        items: list[dict] = []
        n = len(data["text"])
        for i in range(n):
            txt = data["text"][i].strip()
            conf = float(data["conf"][i])
            if not txt or conf < 0:
                continue
            x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            items.append(
                {
                    "page": page_num,
                    "bbox_px": [x, y, x + w, y + h],
                    "text": txt,
                    "score": round(conf / 100.0, 4),
                }
            )
        return items
