import pytesseract
from pytesseract import Output

def recognize(image_path, languages="chi_sim+eng", tesseract_cmd=None):
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = str(tesseract_cmd)
    data = pytesseract.image_to_data(str(image_path), lang=languages, output_type=Output.DICT)
    items = []
    for i, text in enumerate(data["text"]):
        text = (text or "").strip()
        if not text:
            continue
        x, y, w, h = (int(data[k][i]) for k in ("left", "top", "width", "height"))
        try:
            confidence = float(data["conf"][i])
        except (ValueError, TypeError):
            confidence = -1.0
        items.append({"text": text, "bbox_px": [x, y, x+w, y+h], "score": confidence})
    return items
