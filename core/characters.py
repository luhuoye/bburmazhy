"""凉山彝文字符表。主体音节区按需求文件指定的范围生成。"""
def iter_main_characters():
    # U+A000 至 U+A48C，包含两端，共1165个码位
    for cp in range(0xA000, 0xA48D):
        yield chr(cp)

def iter_radicals():
    # 部首辅助区 U+A490 至 U+A4CF，共64个码位
    for cp in range(0xA490, 0xA4D0):
        yield chr(cp)

def write_dictionary(path, include_radicals=False):
    chars = list(iter_main_characters())
    if include_radicals:
        chars.extend(iter_radicals())
    with open(path, "w", encoding="utf-8", newline="\\n") as f:
        f.write("\\n".join(chars) + "\\n")
    return len(chars)
