# -*- coding: utf-8 -*-
"""bburmazhy v1.0.2 核心模块单元测试。"""
from pathlib import Path
import cv2
import numpy as np

from core.yi_chars import get_1165_yi_characters
from dicts.generate_yi_dict import generate_yi_dict
from core.mask_builder import build_masked_page
from core.lang_split import split_token_by_lang
from core.merger import merge_page_results


def test_1165_yi_chars_and_dict(tmp_path: Path):
    chars = get_1165_yi_characters()
    assert len(chars) == 1165
    assert chars[0]["char"] == "ꀀ"
    assert chars[-1]["char"] == "ꒌ"

    dict_file = generate_yi_dict(tmp_path / "yi_dict.txt")
    lines = dict_file.read_text(encoding="utf-8").splitlines()
    assert "ꀀ" in lines
    assert "ꒌ" in lines
    assert "꒐" in lines


def test_mask_and_lang_split_and_merge(tmp_path: Path):
    img = np.full((200, 400, 3), 245, dtype=np.uint8)
    cv2.rectangle(img, (20, 40), (80, 90), (20, 20, 20), -1)
    src_img = tmp_path / "page_0001.png"
    cv2.imwrite(str(src_img), img)

    yi_tokens = [{
        "page": 1,
        "line_id": "L0001",
        "token_id": "T001",
        "bbox_px": [20, 40, 80, 90],
        "yi_text": "ꆈꌠ",
        "score": 0.95,
        "crop_path": "",
    }]
    masked_out = build_masked_page(src_img, yi_tokens, tmp_path / "masked.png", dilate_px=2, method="hybrid")
    assert masked_out.exists()

    parts = split_token_by_lang({
        "page": 1,
        "bbox_px": [100, 40, 220, 90],
        "text": "n.2024",
        "score": 0.9,
    })
    assert [p["type"] for p in parts] == ["en", "num"]
    assert parts[0]["text"] == "n."
    assert parts[1]["text"] == "2024"

    merged = merge_page_results(
        1,
        yi_tokens,
        [{"page": 1, "bbox_px": [100, 40, 220, 90], "text": "n.2024", "score": 0.9}],
        tmp_path / "page_0001.merged.json",
    )
    assert len(merged["lines"]) == 1
    assert merged["lines"][0]["items"][0]["type"] == "yi"
