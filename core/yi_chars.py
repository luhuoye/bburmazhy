# -*- coding: utf-8 -*-
"""凉山规范彝文 1165 音节字库（U+A000-U+A48C）与部首扩展（U+A490-U+A4CF）工具。"""
import unicodedata
from typing import List, Dict

YI_SYLLABLE_START = 0xA000
YI_SYLLABLE_END = 0xA48C  # 共 1165 个音节
YI_RADICAL_START = 0xA490
YI_RADICAL_END = 0xA4CF


def is_yi_syllable_1165(code_point: int) -> bool:
    """判断码点是否属于 1165 个凉山规范彝文音节（U+A000-U+A48C）。"""
    return YI_SYLLABLE_START <= code_point <= YI_SYLLABLE_END


def is_yi_any(ch: str) -> bool:
    """判断单个字符是否属于凉山彝文音节或部首。"""
    if not ch:
        return False
    cp = ord(ch[0])
    return (YI_SYLLABLE_START <= cp <= YI_SYLLABLE_END) or (YI_RADICAL_START <= cp <= YI_RADICAL_END)


def get_1165_yi_characters() -> List[Dict]:
    """返回 1165 个凉山规范彝文字列表（序号 1..1165）。"""
    items: List[Dict] = []
    for idx, cp in enumerate(range(YI_SYLLABLE_START, YI_SYLLABLE_END + 1), start=1):
        ch = chr(cp)
        try:
            u_name = unicodedata.name(ch).replace("YI SYLLABLE ", "")
        except ValueError:
            u_name = f"U+{cp:04X}"
        items.append({
            "index": idx,
            "code": f"U+{cp:04X}",
            "hex": f"{cp:04X}",
            "char": ch,
            "name": u_name,
        })
    return items
