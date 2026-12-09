"""核心语种拆分、掩膜构建与按坐标合并单元测试。"""
from pathlib import Path
import cv2
import numpy as np
from core.lang_split import split_token_by_language
from core.mask_builder import build_masked_page
from core.merger import merge_page_tokens


def test_lang_split_mixed_tokens():
    token = {"text": "n. 彝族 ①2024", "bbox_px": [100, 10, 300, 40], "score": 0.95}
    subs = split_token_by_language(token)
    assert [(s.type, s.text) for s in subs] == [
        ("en", "n."),
        ("zh", "彝族"),
        ("num", "①2024"),
    ]


def test_mask_builder_removes_yi_pixels(tmp_path: Path):
    page = np.full((120, 240, 3), 245, dtype=np.uint8)
    # 模拟黑色彝文笔画
    page[20:50, 20:80] = 10
    src = tmp_path / "page.png"
    dst = tmp_path / "masked.png"
    cv2.imwrite(str(src), page)

    build_masked_page(src, [[20, 20, 80, 50]], dst, pad_px=2, method="border_median")
    masked = cv2.imread(str(dst))
    # 掩膜区域应恢复为接近纸张底色
    assert masked[35, 50].mean() > 230


def test_merge_page_tokens_order():
    lines = [{"line_id": 1, "column": 0, "line_bbox": [10, 10, 400, 50]}]
    yi_tokens = [
        {"page": 1, "line_id": 1, "token_id": 1, "bbox_px": [15, 15, 75, 45], "yi_text": "ꆈꌠ", "score": 0.99}
    ]
    zh_en_raw = [
        {"page": 1, "bbox_px": [85, 18, 220, 44], "text": "n.彝族①", "score": 0.92}
    ]
    merged = merge_page_tokens(page_num=1, page_w=800, lines=lines, yi_tokens=yi_tokens, zh_en_raw_items=zh_en_raw)
    assert len(merged) == 1
    assert merged[0]["line_text"] == "ꆈꌠ n. 彝族 ①"
