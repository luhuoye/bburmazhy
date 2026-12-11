# -*- coding: utf-8 -*-
"""生成凉山彝文字典文件 dicts/yi_dict.txt（涵盖 U+A000-A48C 与 U+A490-A4CF 及常用彝文标点）。"""
from pathlib import Path

YI_PUNCTUATIONS = ["《", "》", "（", "）", "、", "。", "，", "·", "—", "…"]


def generate_yi_dict(output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    chars: list[str] = []

    for cp in range(0xA000, 0xA48C + 1):
        chars.append(chr(cp))

    for cp in range(0xA490, 0xA4CF + 1):
        chars.append(chr(cp))

    for p in YI_PUNCTUATIONS:
        if p not in chars:
            chars.append(p)

    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for ch in chars:
            f.write(f"{ch}\n")
    return out


if __name__ == "__main__":
    default_out = Path(__file__).resolve().parent / "yi_dict.txt"
    path = generate_yi_dict(default_out)
    print(f"已生成彝文字典: {path} (共 {sum(1 for _ in open(path, encoding='utf-8'))} 行)")
