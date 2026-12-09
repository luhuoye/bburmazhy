"""bburmazhy (YiHanDictCropOCR) 命令行入口。"""
import argparse
import json
from pathlib import Path
import cv2

from dicts.build_yi_dict import build_yi_dictionary
from core.pdf_render import render_pdf_to_images
from core.layout_det import LayoutLineDetector
from core.crop_namer import extract_yi_candidate_boxes, save_crop_image, rename_crop_with_yi_text
from core.yi_recognizer import YiCropRecognizer
from core.mask_builder import build_masked_page
from core.zh_en_recognizer import ZhEnRecognizer
from core.merger import merge_page_tokens
from core.exporter import export_csv, export_searchable_pdf, export_audit_report


def cmd_prepare(args: argparse.Namespace) -> None:
    workdir = Path(args.workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    build_yi_dictionary("dicts/yi_dict.txt")

    pages_meta = render_pdf_to_images(
        pdf_path=args.pdf,
        output_dir=workdir,
        dpi=args.dpi,
        start_page=args.start_page,
        end_page=args.end_page,
    )

    detector = LayoutLineDetector(two_column=not args.single_column)
    yi_rec = YiCropRecognizer(
        dict_path="dicts/yi_dict.txt",
        cache_path=str(workdir / "yi_verified_cache.json"),
    )

    all_yi_tokens: list[dict] = []
    layout_by_page: dict[str, list[dict]] = {}

    for pm in pages_meta:
        page_num = pm["page"]
        img_path = pm["image_path"]
        page_img = cv2.imread(img_path)
        lines = detector.detect_lines(img_path)
        layout_by_page[str(page_num)] = lines

        for ln in lines:
            lid = ln["line_id"]
            lx0, ly0, lx1, ly1 = ln["line_bbox"]
            line_crop = page_img[ly0:ly1, lx0:lx1]
            cand_boxes = extract_yi_candidate_boxes(line_crop, ln["line_bbox"])

            for idx, bbox in enumerate(cand_boxes, start=1):
                temp_crop = save_crop_image(
                    page_img=page_img,
                    bbox_px=bbox,
                    crops_dir=workdir / "crops" / "yi",
                    page=page_num,
                    line_id=lid,
                    token_id=idx,
                    yi_text="temp",
                )
                yi_text, score, _ = yi_rec.recognize_crop(temp_crop)
                final_crop = rename_crop_with_yi_text(temp_crop, yi_text)
                all_yi_tokens.append(
                    {
                        "page": page_num,
                        "line_id": lid,
                        "token_id": idx,
                        "bbox_px": bbox,
                        "yi_text": yi_text,
                        "score": score,
                        "crop_path": str(final_crop.as_posix()),
                        "reviewed": False,
                        "status": "unknown" if yi_text == "unknown" else "pending",
                    }
                )

    (workdir / "layout_lines.json").write_text(json.dumps(layout_by_page, ensure_ascii=False, indent=2), encoding="utf-8")
    (workdir / "yi_tokens.json").write_text(json.dumps(all_yi_tokens, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"预处理与彝文裁图完成，共提取 {len(all_yi_tokens)} 个彝文候选裁图。")


def cmd_review(args: argparse.Namespace) -> None:
    from ui.reviewer_ui import launch_reviewer
    launch_reviewer(args.workdir)


def cmd_finalize(args: argparse.Namespace) -> None:
    workdir = Path(args.workdir)
    meta_data = json.loads((workdir / "meta.json").read_text(encoding="utf-8"))
    layout_by_page = json.loads((workdir / "layout_lines.json").read_text(encoding="utf-8"))
    yi_tokens = json.loads((workdir / "yi_tokens.json").read_text(encoding="utf-8"))

    zh_en_rec = ZhEnRecognizer(backend=args.ocr_backend)
    all_merged_lines: list[dict] = []
    merged_by_page: dict[int, list[dict]] = {}

    for pm in meta_data["pages"]:
        page_num = pm["page"]
        page_yi = [t for t in yi_tokens if t["page"] == page_num]
        yi_bboxes = [t["bbox_px"] for t in page_yi]

        masked_path = workdir / "masked" / f"page_{page_num:04d}_masked.png"
        build_masked_page(
            page_image_path=pm["image_path"],
            yi_bboxes=yi_bboxes,
            output_path=masked_path,
            pad_px=2,
            method=args.mask_method,
        )

        zh_en_items = zh_en_rec.recognize_masked_page(masked_path, page_num=page_num)
        lines = layout_by_page.get(str(page_num), [])
        merged_page = merge_page_tokens(
            page_num=page_num,
            page_w=pm["width_px"],
            lines=lines,
            yi_tokens=page_yi,
            zh_en_raw_items=zh_en_items,
            two_column=not args.single_column,
        )
        merged_by_page[page_num] = merged_page
        all_merged_lines.extend(merged_page)

        (workdir / f"page_{page_num:04d}.merged.json").write_text(
            json.dumps(merged_page, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    out_dir = workdir / "output"
    csv_file = export_csv(all_merged_lines, out_dir / "YiHanDict_extracted.csv")
    pdf_file = export_searchable_pdf(meta_data["source_pdf"], meta_data, merged_by_page, out_dir / "YiHanDict_searchable.pdf")
    rep_file = export_audit_report(all_merged_lines, out_dir / "audit_report.json")
    print(f"导出完成：\n- CSV: {csv_file}\n- 双层PDF: {pdf_file}\n- 质检报告: {rep_file}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="bburmazhy", description="《彝汉大词典》局部裁图识别与多语种合并工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_prep = sub.add_parser("prepare", help="渲染PDF、行检测与彝文裁图识别")
    p_prep.add_argument("--pdf", required=True, help="输入扫描PDF路径")
    p_prep.add_argument("--workdir", default="workspace/dict_run", help="工作目录")
    p_prep.add_argument("--dpi", type=int, default=300)
    p_prep.add_argument("--start-page", type=int, default=1)
    p_prep.add_argument("--end-page", type=int, default=None)
    p_prep.add_argument("--single-column", action="store_true")
    p_prep.set_defaults(func=cmd_prepare)

    p_rev = sub.add_parser("review", help="启动PySide6彝文审核界面")
    p_rev.add_argument("--workdir", default="workspace/dict_run")
    p_rev.set_defaults(func=cmd_review)

    p_fin = sub.add_parser("finalize", help="坐标掩膜、中英数识别、合并与导出")
    p_fin.add_argument("--workdir", default="workspace/dict_run")
    p_fin.add_argument("--mask-method", choices=["border_median", "inpaint"], default="border_median")
    p_fin.add_argument("--ocr-backend", choices=["auto", "rapidocr", "tesseract"], default="auto")
    p_fin.add_argument("--single-column", action="store_true")
    p_fin.set_defaults(func=cmd_finalize)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
