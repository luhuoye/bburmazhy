"""阶段E：字符级 Unicode 语种拆分，将混合 token 拆分为 zh / en / num 子 token。"""
from core.models_schema import MergedItem


CIRCLED_NUMS = set("①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳")
EN_ATTACH_PUNCT = set(".,()-/'")


def classify_char(ch: str, prev_type: str | None = None) -> str:
    code = ord(ch)
    if (0xA000 <= code <= 0xA48C) or (0xA490 <= code <= 0xA4CF):
        return "yi"
    if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
        return "en"
    if ch.isdigit() or ch in CIRCLED_NUMS:
        return "num"
    if ch in EN_ATTACH_PUNCT and prev_type == "en":
        return "en"
    if (0x4E00 <= code <= 0x9FFF) or (0x3000 <= code <= 0x303F) or (0xFF00 <= code <= 0xFFEF):
        return "zh"
    # 其余空白或通用标点沿用前一个有效语种（若无则归 zh）
    return prev_type if prev_type in ("zh", "en", "num") else "zh"


def split_token_by_language(token: dict) -> list[MergedItem]:
    """
    将中英数 OCR 输出的单条 token（如 "n. 彝族 ①" 或 "v.说话2024"）
    按字符级语种切分为多个子 token，并按字符长度比例切分水平坐标。
    """
    text: str = token.get("text", "").strip()
    bbox: list[int] = token.get("bbox_px", [0, 0, 0, 0])
    score: float = float(token.get("score", 0.0))

    if not text:
        return []

    segments: list[tuple[str, str]] = []
    cur_type: str | None = None
    cur_chars: list[str] = []

    for ch in text:
        if ch.isspace():
            if cur_chars:
                segments.append((cur_type or "zh", "".join(cur_chars)))
                cur_chars = []
                cur_type = None
            continue

        ch_type = classify_char(ch, prev_type=cur_type)
        if cur_type is None:
            cur_type = ch_type
            cur_chars = [ch]
        elif ch_type == cur_type:
            cur_chars.append(ch)
        else:
            segments.append((cur_type, "".join(cur_chars)))
            cur_type = ch_type
            cur_chars = [ch]

    if cur_chars and cur_type:
        segments.append((cur_type, "".join(cur_chars)))

    total_chars = max(1, sum(len(seg_text) for _, seg_text in segments))
    x0, y0, x1, y1 = bbox
    total_w = max(1, x1 - x0)

    result: list[MergedItem] = []
    cursor_x = float(x0)
    for idx, (seg_type, seg_text) in enumerate(segments):
        ratio = len(seg_text) / total_chars
        next_x = float(x1) if idx == len(segments) - 1 else cursor_x + total_w * ratio
        sub_bbox = [int(round(cursor_x)), y0, max(int(round(cursor_x)) + 1, int(round(next_x))), y1]
        cursor_x = next_x
        result.append(
            MergedItem(
                type=seg_type,
                text=seg_text,
                bbox_px=sub_bbox,
                score=score,
            )
        )
    return result
