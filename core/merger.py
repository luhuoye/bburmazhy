"""按页、行和x坐标合并彝文与中文路结果。"""
from collections import defaultdict
from core.lang_split import split_token

def merge_tokens(yi_tokens, zh_en_items, page=1):
    by_line = defaultdict(list)
    for item in yi_tokens:
        by_line[item.get("line_id", 1)].append({
            "type": "yi", "text": item.get("yi_text", item.get("text", "")),
            "bbox_px": item["bbox_px"], "score": item.get("score", 0.0),
            "crop_path": item.get("crop_path")
        })
    for item in zh_en_items:
        line_id = item.get("line_id", 1)
        by_line[line_id].extend(split_token(
            item["text"], item["bbox_px"], item.get("score", 0.0)))
    output = []
    for line_id, items in sorted(by_line.items()):
        items.sort(key=lambda x: x["bbox_px"][0])
        output.append({
            "page": page, "line_id": line_id, "items": items,
            "line_text": "".join(x["text"] for x in items)
        })
    return output
