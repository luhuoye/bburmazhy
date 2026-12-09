"""阶段A/B：文本行检测、双栏分栏排序与词条行 line_id 聚类。"""
import cv2
import numpy as np

try:
    from rapidocr_onnxruntime import RapidOCR
except ImportError:
    RapidOCR = None


class LayoutLineDetector:
    """只做文本行边界框检测与双栏词典阅读顺序聚类。"""

    def __init__(self, two_column: bool = True, y_merge_tol: int = 16):
        self.two_column = two_column
        self.y_merge_tol = y_merge_tol
        self.engine = RapidOCR(use_rec=False, use_cls=False) if RapidOCR else None

    def detect_lines(self, image_path: str) -> list[dict]:
        img = cv2.imread(image_path)
        if img is None:
            raise FileNotFoundError(f"无法读取图像: {image_path}")
        h, w = img.shape[:2]

        raw_boxes = self._run_det(img)
        if not raw_boxes:
            raw_boxes = self._fallback_morph_det(img)

        return self._sort_and_cluster_lines(raw_boxes, page_w=w)

    def _run_det(self, img: np.ndarray) -> list[list[int]]:
        if self.engine is None:
            return []
        dt_boxes, _ = self.engine(img, use_det=True, use_rec=False, use_cls=False)
        if not dt_boxes:
            return []
        boxes: list[list[int]] = []
        for quad in dt_boxes:
            pts = np.array(quad, dtype=np.float32)
            x0, y0 = int(np.min(pts[:, 0])), int(np.min(pts[:, 1]))
            x1, y1 = int(np.max(pts[:, 0])), int(np.max(pts[:, 1]))
            if (x1 - x0) >= 8 and (y1 - y0) >= 8:
                boxes.append([x0, y0, x1, y1])
        return boxes

    def _fallback_morph_det(self, img: np.ndarray) -> list[list[int]]:
        """无 ONNX 引擎时的 OpenCV 形态学兜底行检测。"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (28, 3))
        dilated = cv2.dilate(binary, kernel, iterations=1)
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = []
        for cnt in contours:
            x, y, bw, bh = cv2.boundingRect(cnt)
            if bw >= 12 and 10 <= bh <= 140:
                boxes.append([x, y, x + bw, y + bh])
        return boxes

    def _sort_and_cluster_lines(self, boxes: list[list[int]], page_w: int) -> list[dict]:
        """双栏词典先分左栏(0)与右栏(1)，再按 y 中心点聚类为词条行。"""
        mid_x = page_w * 0.5
        col_groups: dict[int, list[list[int]]] = {0: [], 1: []}

        for b in boxes:
            cx = (b[0] + b[2]) * 0.5
            col = 0 if (not self.two_column or cx < mid_x) else 1
            col_groups[col].append(b)

        clustered_lines: list[dict] = []
        line_counter = 1
        for col_idx in (0, 1):
            col_boxes = sorted(col_groups[col_idx], key=lambda item: ((item[1] + item[3]) * 0.5, item[0]))
            current_group: list[list[int]] = []
            current_y = -1.0

            for box in col_boxes:
                cy = (box[1] + box[3]) * 0.5
                if not current_group:
                    current_group = [box]
                    current_y = cy
                elif abs(cy - current_y) <= self.y_merge_tol:
                    current_group.append(box)
                    current_y = sum((g[1] + g[3]) * 0.5 for g in current_group) / len(current_group)
                else:
                    clustered_lines.append(self._pack_line(line_counter, col_idx, current_group))
                    line_counter += 1
                    current_group = [box]
                    current_y = cy

            if current_group:
                clustered_lines.append(self._pack_line(line_counter, col_idx, current_group))
                line_counter += 1

        return clustered_lines

    @staticmethod
    def _pack_line(line_id: int, column: int, boxes: list[list[int]]) -> dict:
        boxes_sorted = sorted(boxes, key=lambda b: b[0])
        x0 = min(b[0] for b in boxes_sorted)
        y0 = min(b[1] for b in boxes_sorted)
        x1 = max(b[2] for b in boxes_sorted)
        y1 = max(b[3] for b in boxes_sorted)
        return {
            "line_id": line_id,
            "column": column,
            "line_bbox": [x0, y0, x1, y1],
            "sub_boxes": boxes_sorted,
        }
