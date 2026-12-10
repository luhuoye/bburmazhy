"""按字符级Unicode范围拆分彝文、中文、英文、数字。"""
import unicodedata

CIRCLED_NUMS = set("①②③④⑤⑥⑦⑧⑨⑩")

def char_type(ch):
    cp = ord(ch)
    if 0xA000 <= cp <= 0xA48C or 0xA490 <= cp <= 0xA4CF:
        return "yi"
    if ch.isascii() and ch.isalpha():
        return "en"
    if ch.isdigit() or ch in CIRCLED_NUMS:
        return "num"
    if 0x4E00 <= cp <= 0x9FFF:
        return "zh"
    if ch in ".,()-/":
        return "en_punct"
    return "punct"

def split_token(text, bbox_px, score=0.0):
    """字符级拆分；bbox无法精确到字符时，子token沿用原token框并标记估算。"""
    groups = []
    for ch in text:
        kind = char_type(ch)
        if kind == "en_punct":
            kind = "en" if groups and groups[-1]["type"] == "en" else "punct"
        if groups and groups[-1]["type"] == kind:
            groups[-1]["text"] += ch
        else:
            groups.append({"type": kind, "text": ch})
    x0, y0, x1, y1 = bbox_px
    total = max(1, len(text))
    cursor = x0
    for group in groups:
        width = (x1 - x0) * len(group["text"]) / total
        group["bbox_px"] = [round(cursor), y0, round(cursor + width), y1]
        group["score"] = score
        group["bbox_estimated"] = True
        cursor += width
    return [g for g in groups if g["type"] != "punct"]
