# -*- coding: utf-8 -*-
"""bburmazhy v1.0.2 命令行流水线入口（支持阶段A~G全流程、审核与导出）。"""
import argparse
import json
from pathlib import Path
from typing import Dict, List, Any

from core.pdf_render import import_source_to_pages
from core.layout_det import detect_text_lines, extract_single_yi_char_crops
from core.yi_recognizer import YiRecognizer
from core.crop_namer import crop_and_name_yi_tokens
from core.mask_builder import build_masked_page
from core.zh_en_recognizer import recognize_zh_en_on_masked
from core.merger import merge_page_results
from core.exporter import export_entries_csv, export_searchable_pdf, export_audit_report
from dicts.generate_yi_dict import generate_yi_dict

APP_VERSION = "1.0.1"
APP_NAME = "bburmazhy"


def run_pipeline(
    input_path: str | Path,
    work_dir: str | Path = "output_v101",
    dpi: int = 300,
    dilate_px: int = 2,
    mask_method: str = "hybrid",
    crop_single_chars_label: str | None = None,
) -> Dict[str, Any]:
    """执行完整凉山彝文识别与中英数合并流水线。"""
    base_dir = Path(__file__).resolve().parent
    out = Path(work_dir)
    pages_dir = out / "pages"
    masked_dir = out / "masked"
    crops_yi_dir = base_dir / "crops" / "yi"
    dict_file = base_dir / "dicts" / "yi_dict.txt"

    if not dict_file.exists():
        generate_yi_dict(dict_file)

    page_metas = import_source_to_pages(input_path, pages_dir, dpi=dpi)

    if crop_single_chars_label:
        char_sample_dir = out / "char_samples" / crop_single_chars_label
        for pm in page_metas:
            extract_single_yi_char_crops(pm["image_path"], crop_single_chars_label, char_sample_dir)

    yi_rec = YiRecognizer(dict_path=dict_file)
    all_yi_tokens: List[Dict[str, Any]] = []
    merged_pages: List[Dict[str, Any]] = []

    for pm in page_metas:
        page_no = int(pm["page"])
        page_img = pm["image_path"]

        line_boxes = detect_text_lines(page_img)
        yi_tokens = yi_rec.detect_yi_tokens(page_no, page_img, line_boxes)
        yi_tokens = crop_and_name_yi_tokens(page_img, yi_tokens, crops_yi_dir)
        all_yi_tokens.extend(yi_tokens)

        masked_img = build_masked_page(
            page_img,
            yi_tokens,
            masked_dir / f"page_{page_no:04d}_masked.png",
            dilate_px=dilate_px,
            method=mask_method,
        )
        zh_en_items = recognize_zh_en_on_masked(page_no, masked_img)

        merged_obj = merge_page_results(
            page_no,
            yi_tokens,
            zh_en_items,
            out / f"page_{page_no:04d}.merged.json",
        )
        merged_pages.append(merged_obj)

    yi_tokens_path = out / "yi_tokens.json"
    yi_tokens_path.write_text(json.dumps(all_yi_tokens, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_path = export_entries_csv(merged_pages, out / "yihan_dict_entries.csv")
    pdf_path = export_searchable_pdf(page_metas, merged_pages, out / "YiHanDict_searchable.pdf")
    audit_path = export_audit_report(all_yi_tokens, merged_pages, out / "audit_report.json")

    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "pages_count": len(page_metas),
        "yi_tokens_count": len(all_yi_tokens),
        "yi_tokens_json": str(yi_tokens_path),
        "csv_path": str(csv_path),
        "searchable_pdf": str(pdf_path),
        "audit_report": str(audit_path),
        "page_images": {int(m["page"]): m["image_path"] for m in page_metas},
    }


def main():
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{APP_VERSION} - 凉山彝文识别与词典提取流水线")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_dict = sub.add_parser("build-dict", help="生成凉山彝文字典 yi_dict.txt")
    p_dict.add_argument("--out", default="dicts/yi_dict.txt")

    p_run = sub.add_parser("run", help="运行 PDF/图片 识别与合并流水线")
    p_run.add_argument("--input", required=True, help="输入 PDF 或 PNG/JPG/TIF 路径")
    p_run.add_argument("--out-dir", default="output_v101", help="输出目录")
    p_run.add_argument("--dpi", type=int, default=300, help="PDF 渲染 DPI")
    p_run.add_argument("--dilate", type=int, default=2, help="掩膜膨胀像素 (1-2px)")
    p_run.add_argument("--mask-method", default="hybrid", choices=["mean", "inpaint", "hybrid"])
    p_run.add_argument("--char-label", default=None, help="可选：单字样本裁剪命名的凉山彝文字")

    p_rev = sub.add_parser("review", help="打开 PySide6 人工审核彝文界面")
    p_rev.add_argument("--work-dir", default="output_v101")

    p_exp = sub.add_parser("export", help="基于已有 merged JSON 重新导出 CSV 与可检索 PDF")
    p_exp.add_argument("--work-dir", default="output_v101")

    args = parser.parse_args()
    if args.cmd == "build-dict":
        p = generate_yi_dict(args.out)
        print(f"已生成: {p}")
    elif args.cmd == "run":
        res = run_pipeline(
            args.input,
            work_dir=args.out_dir,
            dpi=args.dpi,
            dilate_px=args.dilate,
            mask_method=args.mask_method,
            crop_single_chars_label=args.char_label,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "review":
        from ui.reviewer_ui import launch_reviewer
        wdir = Path(args.work_dir)
        page_imgs: Dict[int, str] = {}
        for mp in sorted((wdir / "pages").glob("page_*.meta.json")):
            m = json.loads(mp.read_text(encoding="utf-8"))
            page_imgs[int(m["page"])] = m["image_path"]
        launch_reviewer(
            tokens_json_path=wdir / "yi_tokens.json",
            page_images=page_imgs,
            crops_yi_dir=Path(__file__).resolve().parent / "crops" / "yi",
            db_path=wdir / "review_state.sqlite",
        )
    elif args.cmd == "export":
        wdir = Path(args.work_dir)
        metas = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((wdir / "pages").glob("page_*.meta.json"))]
        merged = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(wdir.glob("page_*.merged.json"))]
        yi_toks = json.loads((wdir / "yi_tokens.json").read_text(encoding="utf-8")) if (wdir / "yi_tokens.json").exists() else []
        export_entries_csv(merged, wdir / "yihan_dict_entries.csv")
        export_searchable_pdf(metas, merged, wdir / "YiHanDict_searchable.pdf")
        export_audit_report(yi_toks, merged, wdir / "audit_report.json")
        print(f"已导出至 {wdir}")


if __name__ == "__main__":
    main()
