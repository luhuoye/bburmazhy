def merge_items(yi_items, zh_en_items, y_tolerance=12):
    """基础按行聚类与 x 坐标排序；复杂多栏应先按版面栏区分组。"""
    items = []
    for item in yi_items:
        obj = dict(item); obj["type"] = "yi"; items.append(obj)
    for item in zh_en_items:
        for part in item.get("tokens", [{"type": item.get("type", "unknown"), "text": item["text"]}]):
            obj = dict(item); obj["type"] = part["type"]; obj["text"] = part["text"]
            items.append(obj)
    items.sort(key=lambda x: (x["bbox_px"][1], x["bbox_px"][0]))
    lines = []
    for item in items:
        y = item["bbox_px"][1]
        line = next((v for v in lines if abs(v["anchor_y"] - y) <= y_tolerance), None)
        if line is None:
            line = {"anchor_y": y, "items": []}; lines.append(line)
        line["items"].append(item)
    result = []
    for number, line in enumerate(sorted(lines, key=lambda v: v["anchor_y"]), 1):
        row = sorted(line["items"], key=lambda x: x["bbox_px"][0])
        result.append({"line_id": number, "items": row,
                       "line_text": " ".join(x["text"] for x in row)})
    return result
