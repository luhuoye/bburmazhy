"""阶段式流水线编排；模型识别步骤在模型未配置时保持显式未完成状态。"""
from pathlib import Path
import json
import cv2
from core.pdf_render import render_pdf
from core.layout_det import detect_lines
from core.character_detector import detect_characters
from core.mask_builder import build_masked_image
from core.yi_recognizer import YiRecognizer
from core.zh_en_recognizer import recognize_zh_en
from core.merger import merge_tokens

def process_pdf(pdf_path, work_dir="data/work", dpi=300):
    rendered = render_pdf(pdf_path, Path(work_dir)/"rendered", dpi=dpi)
    return rendered

def analyze_page(image_path):
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"无法读取图片：{image_path}")
    return image, detect_lines(image)

def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
