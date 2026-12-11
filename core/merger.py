# -*- coding: utf-8 -*-
"""阶段F：双路结果按 line_id 与 bbox.x0 升序合并，输出 page_XXXX.merged.json。"""
import json
from pathlib import Path
from typing import List, Dict, Any
from core.lang_split import split_token_by_lang


def _calc_y_center(bbox: List[int]) -> float:
    return (bbox[1] + bbox[3]) * 0.5


def merge_page_results(
    page_num: int,
    yi_tokens: List[Dict[str, Any]],
    zh_en_items: List[Dict[str, Any]],
    output_json_path: str | Path,
    line_y_tol: float = 18.0,
) -> Dict[str, Any]:
    """合并彝文路与中英数路结果，输出 {page, lines: [{line_id, items, line_text}]}。"""
    lines_map: Dict[str, Dict[str, Any]] = {}

    for yt in yi_tokens:
        lid = str(yt.get("line_id", "L0001"))
        lines_map.setdefault(lid, {"line_id": lid, "y_sum": 0.0, "y_cnt": 0, "items": []})
        bbox = list(yt["bbox_px"])
        lines_map[lid]["y_sum"] += _calc_y_center(bbox)
        lines_map[lid]["y_cnt"] += 1
        lines_map[lid]["items"].append({
            "type": "yi",
            "text": yt.get("yi_text", ""),
            "bbox_px": bbox,
            "score": float(yt.get("score", 0.0)),
            "crop_path": yt.get("crop_path", ""),
        })

    known_lines = sorted(
        lines_map.items(),
        key=lambda kv: (kv[1]["y_sum"] / max(1, kv[1]["y_cnt"])),
    )

    for raw_item in zh_en_items:
        sub_tokens = split_token_by_lang(raw_item)
        for st in sub_tokens:
            cy = _calc_y_center(st["bbox_px"])
            assigned_lid = None
            best_diff = float("inf")
            for lid, linfo in known_lines:
                lcy = linfo["y_sum"] / max(1, linfo["y_cnt"])
                diff = abs(cy - lcy)
                if diff <= line_y_tol and diff < best_diff:
                    best_diff = diff
                    assigned_lid = lid
            if assigned_lid is None:
                assigned_lid = f"L{len(lines_map) + 1:04d}"
                lines_map[assigned_lid] = {
                    "line_id": assigned_lid,
                    "y_sum": cy,
                    "y_cnt": 1,
                    "items": [],
                }
                known_lines = sorted(
                    lines_map.items(),
                    key=lambda kv: (kv[1]["y_sum"] / max(1, kv[1]["y_cnt"])),
                )
            lines_map[assigned_lid]["items"].append({
                "type": st["type"],
                "text": st["text"],
                "bbox_px": st["bbox_px"],
                "score": st["score"],
            })

    merged_lines: List[Dict[str, Any]] = []
    for lid in sorted(lines_map.keys()):
        entry = lines_map[lid]
        items_sorted = sorted(entry["items"], key=lambda it: it["bbox_px"][0])
        line_text = " ".join(it["text"] for it in items_sorted if it.get("text"))
        merged_lines.append({
            "page": page_num,
            "line_id": lid,
            "items": items_sorted,
            "line_text": line_text,
        })

    payload = {
        "page": page_num,
        "lines": merged_lines,
    }
    out_p = Path(output_json_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload
