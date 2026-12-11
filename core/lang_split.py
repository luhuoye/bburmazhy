# -*- coding: utf-8 -*-
"""阶段F：语种细分器（字符级 Unicode 判定拆分为 yi / en / num / zh 子 token）。"""
from typing import List, Dict, Any

CIRCLED_NUMS = set("①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳")
EN_ATTACHED_PUNCT = set(".,()-/")


def classify_char_lang(ch: str, prev_type: str | None = None, next_ch: str | None = None) -> str:
    """按字符级规则判定语种：yi / en / num / zh。"""
    cp = ord(ch)

    # 1. 凉山彝文音节 U+A000-A48C 或部首 U+A490-A4CF
    if (0xA000 <= cp <= 0xA48C) or (0xA490 <= cp <= 0xA4CF):
        return "yi"

    # 2. 阿拉伯数字 0-9 或序号 ①②③...
    if ("0" <= ch <= "9") or (ch in CIRCLED_NUMS):
        return "num"

    # 3. ASCII 字母 A-Z a-z
    if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
        return "en"

    # 4. 紧跟字母或词性标记（如 n. v. adj. adv.）时的常见英文标点归 en
    if ch in EN_ATTACHED_PUNCT and (
        prev_type == "en"
        or (next_ch is not None and (("A" <= next_ch <= "Z") or ("a" <= next_ch <= "z")))
    ):
        return "en"

    # 5. CJK 统一汉字 U+4E00-9FFF
    if 0x4E00 <= cp <= 0x9FFF:
        return "zh"

    return "en" if prev_type == "en" else "zh"


def split_token_by_lang(token_item: Dict[str, Any]) -> List[Dict[str, Any]]:
    """将混合行内 token（如 'n.2024' 或 '彝族①'）按字符级切分为连续同语种的子 token。"""
    text = str(token_item.get("text", "")).strip()
    if not text:
        return []

    bbox = list(token_item.get("bbox_px", [0, 0, 0, 0]))
    score = float(token_item.get("score", 0.0))
    page = int(token_item.get("page", 1))

    segments: List[tuple[str, str]] = []
    cur_type: str | None = None
    buf: List[str] = []

    for idx, ch in enumerate(text):
        if ch.isspace():
            continue
        next_ch = text[idx + 1] if idx + 1 < len(text) else None
        ctype = classify_char_lang(ch, prev_type=cur_type, next_ch=next_ch)
        if cur_type is None or ctype == cur_type:
            buf.append(ch)
            cur_type = ctype
        else:
            segments.append((cur_type, "".join(buf)))
            buf = [ch]
            cur_type = ctype

    if cur_type is not None and buf:
        segments.append((cur_type, "".join(buf)))

    x0, y0, x1, y1 = bbox
    total_w = max(1, x1 - x0)
    total_chars = max(1, sum(len(seg_txt) for _, seg_txt in segments))
    cur_x = float(x0)

    sub_tokens: List[Dict[str, Any]] = []
    for seg_type, seg_txt in segments:
        seg_w = total_w * (len(seg_txt) / total_chars)
        sx0 = int(round(cur_x))
        sx1 = int(round(cur_x + seg_w))
        cur_x += seg_w
        sub_tokens.append({
            "page": page,
            "type": seg_type,
            "text": seg_txt,
            "bbox_px": [sx0, y0, sx1, y1],
            "score": score,
        })
    return sub_tokens
