"""阶段B：基于裁切图片与独立凉山彝文字典的优先识别器（含同文档词表缓存）。"""
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np

try:
    from rapidocr_onnxruntime import RapidOCR
except ImportError:
    RapidOCR = None


def is_yi_char(ch: str) -> bool:
    code = ord(ch)
    return (0xA000 <= code <= 0xA48C) or (0xA490 <= code <= 0xA4CF)


def yi_char_ratio(text: str) -> float:
    if not text:
        return 0.0
    yi_count = sum(1 for c in text if is_yi_char(c))
    return yi_count / len(text)


class YiCropRecognizer:
    """
    读取已裁切的单张候选图片进行凉山彝文识别：
    1. 优先命中同文档已审核视觉哈希缓存（提升同一本词典的一致字形识别率）。
    2. 调用专用彝文 ONNX rec 模型 + yi_dict.txt。
    3. 冷启动未挂载专用彝文模型时，保留占位输出并标记 unknown 供审核并积累微调数据。
    """

    def __init__(
        self,
        dict_path: str = "dicts/yi_dict.txt",
        rec_model_path: str | None = "models/yi_rec.onnx",
        cache_path: str | None = None,
    ):
        self.dict_path = Path(dict_path)
        self.rec_model_path = Path(rec_model_path) if rec_model_path else None
        self.cache_path = Path(cache_path) if cache_path else None
        self.vocab = self._load_vocab()
        self.cache: dict[str, dict] = self._load_cache()
        self.rec_engine = self._init_engine()

    def _load_vocab(self) -> set[str]:
        if not self.dict_path.exists():
            return set()
        return {line.strip() for line in self.dict_path.read_text(encoding="utf-8").splitlines() if line.strip()}

    def _load_cache(self) -> dict[str, dict]:
        if self.cache_path and self.cache_path.exists():
            return json.loads(self.cache_path.read_text(encoding="utf-8"))
        return {}

    def save_cache(self) -> None:
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self.cache, ensure_ascii=False, indent=2), encoding="utf-8")

    def _init_engine(self):
        if RapidOCR and self.rec_model_path and self.rec_model_path.exists() and self.dict_path.exists():
            return RapidOCR(
                use_det=False,
                use_cls=False,
                use_rec=True,
                rec_model_path=str(self.rec_model_path),
                rec_keys_path=str(self.dict_path),
            )
        return None

    @staticmethod
    def compute_image_dhash(img: np.ndarray) -> str:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        resized = cv2.resize(gray, (17, 16), interpolation=cv2.INTER_AREA)
        diff = resized[:, 1:] > resized[:, :-1]
        bits = "".join("1" if v else "0" for v in diff.flatten())
        return hashlib.sha1(bits.encode("ascii")).hexdigest()[:16]

    def update_verified_cache(self, crop_path: str | Path, verified_yi_text: str) -> None:
        img = self._read_unicode_image(crop_path)
        if img is None or not verified_yi_text or verified_yi_text == "unknown":
            return
        dhash = self.compute_image_dhash(img)
        self.cache[dhash] = {"yi_text": verified_yi_text, "score": 0.99}
        self.save_cache()

    @staticmethod
    def _read_unicode_image(img_path: str | Path) -> np.ndarray | None:
        p = Path(img_path)
        if not p.exists():
            return None
        data = np.frombuffer(p.read_bytes(), dtype=np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)

    def recognize_crop(self, crop_path: str | Path) -> tuple[str, float, list[str]]:
        """返回 (最佳彝文结果, 置信度, Top3候选列表)。"""
        img = self._read_unicode_image(crop_path)
        if img is None:
            return "unknown", 0.0, []

        # 1. 同文档高频字形缓存命中
        dhash = self.compute_image_dhash(img)
        if dhash in self.cache:
            hit = self.cache[dhash]
            txt = hit["yi_text"]
            return txt, float(hit.get("score", 0.98)), [txt]

        # 2. 专用凉山彝文识别模型推理
        if self.rec_engine is not None:
            res, _ = self.rec_engine(img, use_det=False, use_cls=False, use_rec=True)
            if res:
                raw_text, score = res[0][0], float(res[0][1])
                filtered = "".join(c for c in raw_text if c in self.vocab or is_yi_char(c))
                if filtered and yi_char_ratio(filtered) > 0.6:
                    return filtered, score, [filtered]

        # 3. 冷启动占位（待人工审核后积累数据微调）
        return "unknown", 0.0, []
