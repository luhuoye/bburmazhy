from pathlib import Path
from PIL import Image

def safe_character_filename(character):
    if not character:
        raise ValueError("字符不能为空")
    invalid = '<>:"/\\|?*'
    if character in {".", ".."} or any(c in invalid or ord(c) < 32 for c in character):
        return "_".join(f"U+{ord(c):04X}" for c in character)
    return character

def save_named_crop(page_image, bbox, character, output_dir):
    image = Image.open(page_image).convert("RGB")
    x0, y0, x1, y1 = map(int, bbox)
    if x0 < 0 or y0 < 0 or x1 > image.width or y1 > image.height or x1 <= x0 or y1 <= y0:
        raise ValueError("裁剪坐标超出页面范围或尺寸无效")
    crop = image.crop((x0, y0, x1, y1))
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = safe_character_filename(character)
    target = output_dir / f"{stem}.png"
    index = 2
    while target.exists():
        target = output_dir / f"{stem}_{index}.png"
        index += 1
    crop.save(target)
    return target
