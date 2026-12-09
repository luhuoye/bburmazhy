"""利用人工审核通过并按彝文命名的裁切图片生成 PaddleOCR 微调训练集。"""
import json
from pathlib import Path


def build_paddle_rec_dataset(workdir: str | Path, out_dir: str | Path) -> None:
    wdir = Path(workdir)
    odir = Path(out_dir)
    odir.mkdir(parents=True, exist_ok=True)

    tokens = json.loads((wdir / "yi_tokens.json").read_text(encoding="utf-8"))
    lines: list[str] = []
    for t in tokens:
        if t.get("reviewed") and t.get("yi_text") not in ("", "unknown"):
            crop = Path(t["crop_path"]).resolve()
            if crop.exists():
                lines.append(f"{crop.as_posix()}\t{t['yi_text']}")

    label_file = odir / "rec_gt_train.txt"
    label_file.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    print(f"已导出 {len(lines)} 条已审核彝文微调样本至 {label_file}")


if __name__ == "__main__":
    build_paddle_rec_dataset("workspace/dict_run", "workspace/finetune_data")
