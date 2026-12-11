# -*- coding: utf-8 -*-
"""阶段C：凉山彝文优先识别（使用独立 yi_dict.txt，判定彝文比例 > 0.6）。"""
from pathlib import Path
from typing import List, Dict, Any
import cv2
from core.yi_chars import is_yi_any


class YiRecognizer:
    """凉山彝文识别器骨架（支持 RapidOCR/PaddleOCR rec + 自定义 yi_dict.txt，预留微调权重接入）。"""

    def __init__(self, dict_path: str | Path, model_path: str | Path | None = None):
        self.dict_path = Path(dict_path)
        self.model_path = Path(model_path) if model_path else None
        self.yi_charset: set[str] = set()
        if self.dict_path.exists():
            for line in self.dict_path.read_text(encoding="utf-8").splitlines():
                ch = line.strip()
                if ch:
                    self.yi_charset.add(ch)

    @staticmethod
    def calc_yi_ratio(text: str) -> float:
        """计算文本中凉山彝文字符占比。"""
        non_space = [c for c in text if not c.isspace()]
        if not non_space:
            return 0.0
        yi_cnt = sum(1 for c in non_space if is_yi_any(c))
        return yi_cnt / len(non_space)

    def recognize_crop(self, crop_bgr) -> tuple[str, float]:
        """识别单个裁图中的彝文，返回 (识别文本, 置信度)。"""
        if crop_bgr is None or crop_bgr.size == 0:
            return "unknown", 0.0

        try:
            from rapidocr_onnxruntime import RapidOCR  # type: ignore
            if not hasattr(self, "_ocr_engine"):
                kwargs = {}
                if self.model_path and self.model_path.exists():
                    kwargs["rec_model_path"] = str(self.model_path)
                if self.dict_path.exists():
                    kwargs["rec_keys_path"] = str(self.dict_path)
                self._ocr_engine = RapidOCR(**kwargs) if kwargs else RapidOCR()
            rec_res, _ = self._ocr_engine(crop_bgr, use_det=False, use_cls=False, use_rec=True)
            if rec_res:
                best_txt, best_score = "", 0.0
                for item in rec_res:
                    txt = str(item[0]).strip()
                    sc = float(item[1]) if len(item) > 1 and item[1] is not None else 0.0
                    filtered = "".join(c for c in txt if is_yi_any(c) or c in self.yi_charset)
                    if filtered and sc >= best_score:
                        best_txt, best_score = filtered, sc
                if best_txt:
                    return best_txt, best_score
        except Exception:
            pass

        return "unknown", 0.30

    def detect_yi_tokens(self, page_num: int, page_image_path: str | Path, line_boxes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """对行候选框执行彝文识别；彝文 Unicode 比例 > 0.6 判定为彝文 token。"""
        img = cv2.imread(str(page_image_path))
        if img is None:
            return []
        h_img, w_img = img.shape[:2]
        yi_tokens: List[Dict[str, Any]] = []

        for box in line_boxes:
            x0, y0, x1, y1 = box["bbox_px"]
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(w_img, x1), min(h_img, y1)
            if x1 <= x0 or y1 <= y0:
                continue
            crop = img[y0:y1, x0:x1]
            pred_text, score = self.recognize_crop(crop)
            ratio = self.calc_yi_ratio(pred_text)

            if ratio > 0.6:
                yi_tokens.append({
                    "page": page_num,
                    "line_id": box["line_id"],
                    "token_id": box["token_id"],
                    "bbox_px": [x0, y0, x1, y1],
                    "yi_text": pred_text,
                    "score": round(float(score), 4),
                    "crop_path": "",
                })
        return yi_tokens
