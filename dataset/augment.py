"""轻量数据增强；增强结果只用于训练，不替代真实样本。"""
import cv2, random
import numpy as np

def augment_image(image):
    angle = random.uniform(-4, 4)
    scale = random.uniform(0.94, 1.06)
    h, w = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((w/2, h/2), angle, scale)
    out = cv2.warpAffine(image, matrix, (w, h), borderMode=cv2.BORDER_REPLICATE)
    alpha = random.uniform(0.85, 1.15)
    beta = random.randint(-12, 12)
    out = cv2.convertScaleAbs(out, alpha=alpha, beta=beta)
    if random.random() < 0.3:
        noise = np.random.normal(0, 4, out.shape).astype(np.int16)
        out = np.clip(out.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return out
