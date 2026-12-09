"""阶段E：以词条行 line_id 为锚点，行内按 bbox.x0 升序合并 yi + zh + en + num。"""
from core.models_schema import MergedItem
from core.lang_split import split_token_by_language


def assign_line_id_by_y(bbox: list[int], lines: list[dict], page_w: int, two_column: bool = True) -> int:
    """将掩膜图识别出的中英数子 token 匹配到最近的同栏词条行 line_id。"""
    if not lines:
        return 1
    cx = (bbox[0] + bbox[2]) * 0.5
    cy = (bbox[1] + bbox[3]) * 0.5
    target_col = 0 if (not two_column or cx < page_w * 0.5) else 1

    best_line = lines[0]
    best_dist = float("inf")
    for line in lines:
        if two_column and line.get("column", 0) != target_col:
            continue
        ly0, ly1 = line["line_bbox"][1], line["line_bbox"][3]
        lcy = (ly0 + ly1) * 0.5
        dist = abs(cy - lcy)
        if dist < best_dist:
            best_dist = dist
            best_line = line
    return int(best_line["line_id"])


def merge_page_tokens(
    page_num: int,
    page_w: int,
    lines: list[dict],
    yi_tokens: list[dict],
    zh_en_raw_items: list[dict],
    two_column: bool = True,
) -> list[dict]:
    line_buckets: dict[int, list[MergedItem]] = {int(ln["line_id"]): [] for ln in lines}

    # 1. 放入已审核的凉山彝文 token
    for yt in yi_tokens:
        lid = int(yt["line_id"])
        line_buckets.setdefault(lid, []).append(
            MergedItem(
                type="yi",
                text=yt["yi_text"],
                bbox_px=yt["bbox_px"],
                score=float(yt.get("score", 0.0)),
                crop_path=yt.get("crop_path"),
            )
        )

    # 2. 拆分中英数 token 并分配至对应行
    for raw in zh_en_raw_items:
        sub_items = split_token_by_language(raw)
        for item in sub_items:
            if item.type == "yi":
                # 防止漏掩膜残影混入中英数路
                continue
            lid = assign_line_id_by_y(item.bbox_px, lines, page_w=page_w, two_column=two_column)
            line_buckets.setdefault(lid, []).append(item)

    # 3. 行内按 x0 升序排列并生成规范拼接文本
    merged_lines: list[dict] = []
    for lid in sorted(line_buckets.keys()):
        items = sorted(line_buckets[lid], key=lambda m: m.bbox_px[0])
        if not items:
            continue
        line_text = _join_items_cleanly(items)
        merged_lines.append(
            {
                "page": page_num,
                "line_id": lid,
                "items": [it.to_dict() for it in items],
                "line_text": line_text,
            }
        )
    return merged_lines


def _join_items_cleanly(items: list[MergedItem]) -> str:
    parts: list[str] = []
    for idx, it in enumerate(items):
        if idx == 0:
            parts.append(it.text)
            continue
        prev = items[idx - 1]
        # 中文连续片段紧密拼接，其余语种切换处保留单个空格
        if prev.type == "zh" and it.type == "zh":
            parts.append(it.text)
        else:
            parts.append(" " + it.text)
    return "".join(parts).strip()
