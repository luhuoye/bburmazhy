"""中文路OCR接口：输入必须是彝文坐标掩膜后的页面。"""
import shutil
import pytesseract
from pytesseract import Output

def recognize_zh_en(masked_image, lang="chi_sim+eng", tesseract_cmd=None):
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    if not shutil.which(pytesseract.pytesseract.tesseract_cmd) and not tesseract_cmd:
        raise RuntimeError("未找到Tesseract，请安装并在设置中指定tesseract.exe路径。")
    data = pytesseract.image_to_data(masked_image, lang=lang, output_type=Output.DICT)
    items = []
    for i, text in enumerate(data["text"]):
        text = text.strip()
        if not text:
            continue
        x, y = data["left"][i], data["top"][i]
        w, h = data["width"][i], data["height"][i]
        conf = float(data["conf"][i]) if str(data["conf"][i]).replace("-", "").isdigit() else 0
        items.append({"text": text, "bbox_px": [x, y, x+w, y+h],
                      "score": max(0.0, conf / 100.0)})
    return items
