"""全局数据结构定义，统一像素坐标系 (page_XXXX.png)。"""
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class BBox:
    x0: int
    y0: int
    x1: int
    y1: int

    def width(self) -> int:
        return max(0, self.x1 - self.x0)

    def height(self) -> int:
        return max(0, self.y1 - self.y0)

    def expand(self, pad: int, max_w: int, max_h: int) -> "BBox":
        return BBox(
            x0=max(0, self.x0 - pad),
            y0=max(0, self.y0 - pad),
            x1=min(max_w, self.x1 + pad),
            y1=min(max_h, self.y1 + pad),
        )

    def to_list(self) -> list[int]:
        return [self.x0, self.y0, self.x1, self.y1]


@dataclass
class YiToken:
    page: int
    line_id: int
    token_id: int
    bbox_px: list[int]
    yi_text: str
    score: float
    crop_path: str
    reviewed: bool = False
    status: str = "pending"  # pending / approved / unknown

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MergedItem:
    type: str  # "yi" | "zh" | "en" | "num"
    text: str
    bbox_px: list[int]
    score: float
    crop_path: Optional[str] = None

    def to_dict(self) -> dict:
        data = {
            "type": self.type,
            "text": self.text,
            "bbox_px": self.bbox_px,
            "score": round(self.score, 4),
        }
        if self.crop_path:
            data["crop_path"] = self.crop_path
        return data
