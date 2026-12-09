"""生成凉山规范彝文识别字典 (U+A000–U+A48C 音节区 & U+A490–U+A4CF 部首区)。"""
from pathlib import Path


def build_yi_dictionary(output_path: str = "dicts/yi_dict.txt") -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    chars: list[str] = []
    # 凉山规范彝文音节区: U+A000 ~ U+A48C
    for code in range(0xA000, 0xA48C + 1):
        chars.append(chr(code))

    # 凉山彝文部首区: U+A490 ~ U+A4CF (过滤未分配码位)
    for code in range(0xA490, 0xA4C6 + 1):
        chars.append(chr(code))

    # 词典中紧贴彝文出现的常见标点（如顿号、连字符、隔音符号）
    extra_symbols = ["ꀀ", "·", "-", "、", "（", "）"]
    for sym in extra_symbols:
        if sym not in chars:
            chars.append(sym)

    out.write_text("\n".join(chars) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    dict_file = build_yi_dictionary()
    print(f"已生成凉山彝文字典: {dict_file}，共 {len(dict_file.read_text(encoding='utf-8').splitlines())} 个字符。")
