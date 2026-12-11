# -*- coding: utf-8 -*-
"""阶段C：彝文精确裁图与命名，保存至 crops/yi/pageXXXX_lineYY_tokenZZ_<yi_text>.png。"""
import re
from pathlib import Path
from typing import List, Dict, Any
import cv2


def sanitize_yi_label(text: str) -> str:
    """清理文件名非法字符，低置信或空结果统一归为 unknown。"""
    cleaned = re.sub(r'[\\/:*?"<>|\s]+', "", (text or "").strip())
    return cleaned if cleaned else "unknown"


def crop_and_name_yi_tokens(
    page_image_path: str | Path,
    yi_tokens: List[Dict[str, Any]],
    crops_yi_dir: str | Path,
    low_conf_threshold: float = 0.85,
) -> List[Dict[str, Any]]:
    """裁剪彝文 bbox 并按规范命名；低置信度（score < 0.85）标记为 unknown 等待审核。"""
    img = cv2.imread(str(page_image_path))
    if img is None:
        return yi_tokens

    out_dir = Path(crops_yi_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    h_img, w_img = img.shape[:2]

    for tok in yi_tokens:
        page_no = int(tok["page"])
        line_num = re.sub(r"\D", "", str(tok["line_id"])).zfill(2) or "00"
        tok_num = re.sub(r"\D", "", str(tok["token_id"])).zfill(2) or "00"
        score = float(tok.get("score", 0.0))

        label = sanitize_yi_label(tok.get("yi_text", "unknown"))
        if score < low_conf_threshold or label == "unknown":
            label = "unknown"
            tok["yi_text"] = "unknown"

        x0, y0, x1, y1 = tok["bbox_px"]
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(w_img, int(x1)), min(h_img, int(y1))
        if x1 > x0 and y1 > y0:
            crop_img = img[y0:y1, x0:x1]
            fname = f"page{page_no:04d}_line{line_num}_token{tok_num}_{label}.png"
            fpath = out_dir / fname
            cv2.imwrite(str(fpath), crop_img)
            tok["crop_path"] = str(fpath)

    return yi_tokens


def rename_crop_on_review(token: Dict[str, Any], new_yi_text: str, crops_yi_dir: str | Path) -> str:
    """人工审核修改彝文后，同步重命名裁图文件并更新 token['crop_path'] 与 token['yi_text']。"""
    clean_text = sanitize_yi_label(new_yi_text)
    token["yi_text"] = clean_text
    old_path_str = token.get("crop_path", "")
    if not old_path_str:
        return ""
    old_path = Path(old_path_str)
    if not old_path.exists():
        return old_path_str

    page_no = int(token["page"])
    line_num = re.sub(r"\D", "", str(token["line_id"])).zfill(2) or "00"
    tok_num = re.sub(r"\D", "", str(token["token_id"])).zfill(2) or "00"
    new_path = Path(crops_yi_dir) / f"page{page_no:04d}_line{line_num}_token{tok_num}_{clean_text}.png"
    if new_path != old_path:
        if new_path.exists():
            new_path.unlink()
        old_path.rename(new_path)
    token["crop_path"] = str(new_path)
    return str(new_path)
