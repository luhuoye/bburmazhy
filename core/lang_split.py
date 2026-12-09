def char_type(ch):
    cp = ord(ch)
    if 0xA000 <= cp <= 0xA48C or 0xA490 <= cp <= 0xA4CF:
        return "yi"
    if 0x4E00 <= cp <= 0x9FFF:
        return "zh"
    if ch.isascii() and ch.isalpha():
        return "en"
    if ch.isdigit() or ch in "①②③④⑤⑥⑦⑧⑨⑩":
        return "num"
    if ch.isspace():
        return "space"
    return "punct"

def split_text(text):
    tokens = []
    for ch in text:
        typ = char_type(ch)
        if typ == "space":
            continue
        if typ == "punct" and ch == "." and tokens and tokens[-1]["type"] == "en":
            tokens[-1]["text"] += ch
        elif tokens and tokens[-1]["type"] == typ:
            tokens[-1]["text"] += ch
        else:
            tokens.append({"type": typ, "text": ch})
    return tokens
