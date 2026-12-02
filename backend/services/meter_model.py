"""Run the YOLO OBB digit model (exported to ONNX) with OpenCV DNN, without torch or ultralytics.

This is a NumPy port of what ``ultralytics`` 8.4 does for ``model(img, rect=True,
imgsz=1280, conf=0.5, save=True, save_txt=True)`` on an OBB model: letterbox,
inference, class-aware rotated NMS (probabilistic IoU), rescaling, the YOLO OBB
label file and the annotated image. Keeping the output identical matters because
the label files are reused as training data (see ``export_training_data``).

``models/best.onnx`` and ``models/best.json`` (class names) are generated from
``models/best.pt`` when the Docker image is built; locally, run
``python scripts/export_onnx.py`` (needs ``requirements-model.txt``).
"""

import json
import os
import threading
from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np

MODEL_PATH = "models/best.onnx"
IMGSZ = 1280
CONF = 0.5
IOU = 0.5  # ultralytics PREDICT_IOU
MAX_DET = 300
MAX_NMS = 30000
MAX_WH = 7680  # per-class offset that keeps NMS class-aware
PAD_VALUE = 114

# ultralytics.utils.plotting.Colors palette (RGB)
PALETTE = [(4, 42, 255), (11, 219, 235), (243, 243, 243), (0, 223, 183), (17, 31, 104), (255, 111, 221),
           (255, 68, 79), (204, 237, 0), (0, 243, 68), (189, 0, 255), (0, 180, 255), (221, 0, 186),
           (0, 255, 255), (38, 192, 0), (1, 255, 179), (125, 36, 255), (123, 0, 104), (255, 27, 108),
           (252, 109, 47), (162, 255, 11)]


@dataclass
class Detection:
    xywhr: np.ndarray  # centre x, centre y, width, height, rotation (radians) in original-image pixels
    conf: float
    cls: int
    name: str

    @property
    def x_center(self) -> float:
        return float(self.xywhr[0])


class MeterModel:
    def __init__(self, path: str = MODEL_PATH):
        self.net = cv2.dnn.readNetFromONNX(path)
        with open(os.path.splitext(path)[0] + ".json", encoding="utf-8") as f:
            meta = json.load(f)
        self.names: dict[int, str] = {int(k): v for k, v in meta["names"].items()}
        self.stride = int(meta.get("stride", 32))
        self._lock = threading.Lock()  # a cv2.dnn Net must not run two forward passes at once

    def predict(self, image: str | np.ndarray, save_dir: str | None = None, conf: float = CONF) -> list[Detection]:
        """Detect digits in an image path or BGR array, sorted by confidence (highest first).

        With ``save_dir`` (path input only), also write the annotated image (``<stem>.jpg``)
        and the YOLO OBB label file (``labels/<stem>.txt``) there, like ultralytics' save/save_txt.
        """
        image_path = image if isinstance(image, str) else None
        if image_path is not None:
            image = imread(image_path)
            if image is None:
                raise ValueError(f"Cannot read image {image_path}")
        blob, input_shape = self._preprocess(image)
        with self._lock:
            self.net.setInput(blob)
            output = self.net.forward()
        detections = self._postprocess(output[0], input_shape, image.shape[:2], conf)
        if save_dir is not None and image_path is not None:
            stem = os.path.splitext(os.path.basename(image_path))[0]
            os.makedirs(os.path.join(save_dir, "labels"), exist_ok=True)
            cv2.imwrite(os.path.join(save_dir, f"{stem}.jpg"), self.plot(image, detections))
            if detections:
                with open(os.path.join(save_dir, "labels", f"{stem}.txt"), "a", encoding="utf-8") as f:
                    f.writelines(label_line(d, image.shape[:2]) + "\n" for d in detections)
        return detections

    def _preprocess(self, image: np.ndarray) -> tuple[np.ndarray, tuple[int, int]]:
        """LetterBox(auto=True): scale the long side to IMGSZ, pad to a multiple of the stride."""
        h, w = image.shape[:2]
        r = min(IMGSZ / h, IMGSZ / w)
        new_w, new_h = max(round(w * r), 1), max(round(h * r), 1)
        dw, dh = (IMGSZ - new_w) % self.stride / 2, (IMGSZ - new_h) % self.stride / 2
        if (w, h) != (new_w, new_h):
            image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        top, bottom = round(dh - 0.1), round(dh + 0.1)
        left, right = round(dw - 0.1), round(dw + 0.1)
        image = cv2.copyMakeBorder(image, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(PAD_VALUE,) * 3)
        blob = np.ascontiguousarray(image[..., ::-1].transpose(2, 0, 1)[None], dtype=np.float32) / 255.0
        return blob, image.shape[:2]

    def _postprocess(self, pred: np.ndarray, input_shape, orig_shape, conf_thres: float) -> list[Detection]:
        nc = len(self.names)
        pred = pred.T  # (anchors, 4 + nc + 1): xywh, class scores, angle
        scores = pred[:, 4:4 + nc]
        conf = scores.max(1)
        keep = conf > conf_thres
        pred, conf, cls = pred[keep], conf[keep], scores[keep].argmax(1)
        if len(pred) > MAX_NMS:
            top = conf.argsort()[::-1][:MAX_NMS]
            pred, conf, cls = pred[top], conf[top], cls[top]
        rboxes = np.concatenate([pred[:, :4], pred[:, -1:]], axis=1).astype(np.float32)  # float32 like torch

        nms_boxes = rboxes.copy()
        nms_boxes[:, :2] += cls[:, None] * MAX_WH
        order = rotated_nms(nms_boxes, conf, IOU)[:MAX_DET]

        rboxes = scale_xywh(rboxes[order], input_shape, orig_shape)
        return [Detection(rboxes[i], float(conf[j]), int(cls[j]), self.names[int(cls[j])])
                for i, j in enumerate(order)]

    def plot(self, image: np.ndarray, detections: list[Detection]) -> np.ndarray:
        """Draw rotated boxes and ``name conf`` labels like ultralytics' Annotator."""
        im = image.copy()
        lw = max(round(sum(im.shape) / 2 * 0.003), 2)
        tf, sf = max(lw - 1, 1), lw / 3
        for d in reversed(detections):
            r, g, b = PALETTE[d.cls % len(PALETTE)]
            color = (b, g, r)
            corners = xywhr_to_corners(d.xywhr)
            cv2.polylines(im, [corners.astype(int)], True, color, lw)
            label = f"{d.name} {d.conf:.2f}"
            p1 = tuple(max(int(v), 0) for v in corners.min(0))
            w, h = cv2.getTextSize(label, 0, fontScale=sf, thickness=tf)[0]
            h += 3
            outside = p1[1] >= h
            if p1[0] > im.shape[1] - w:
                p1 = im.shape[1] - w, p1[1]
            p2 = p1[0] + w, p1[1] - h if outside else p1[1] + h
            cv2.rectangle(im, p1, p2, color, -1, cv2.LINE_AA)
            txt = (104, 31, 17) if 0.299 * r + 0.587 * g + 0.114 * b > 150 else (255, 255, 255)
            cv2.putText(im, label, (p1[0], p1[1] - 2 if outside else p1[1] + h - 1), 0, sf, txt,
                        thickness=tf, lineType=cv2.LINE_AA)
        return im


@lru_cache(maxsize=1)
def get_model() -> MeterModel:
    """Load the model once per process."""
    return MeterModel()


def imread(path: str) -> np.ndarray | None:
    data = np.fromfile(path, np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None  # applies EXIF orientation


def scale_xywh(boxes: np.ndarray, input_shape, orig_shape) -> np.ndarray:
    """ultralytics.utils.ops.scale_boxes(..., xywh=True): undo the letterbox."""
    gain = min(input_shape[0] / orig_shape[0], input_shape[1] / orig_shape[1])
    new_h, new_w = (max(round(x * gain), 1) for x in orig_shape)
    gain_y, gain_x = new_h / orig_shape[0], new_w / orig_shape[1]
    pad_x = round((input_shape[1] - new_w) / 2 - 0.1)
    pad_y = round((input_shape[0] - new_h) / 2 - 0.1)
    boxes = boxes.copy()
    boxes[:, 0] = (boxes[:, 0] - pad_x) / gain_x
    boxes[:, 1] = (boxes[:, 1] - pad_y) / gain_y
    boxes[:, 2] /= gain_x
    boxes[:, 3] /= gain_y
    return boxes


def _covariance(boxes: np.ndarray):
    a, b, c = boxes[:, 2] ** 2 / 12, boxes[:, 3] ** 2 / 12, boxes[:, 4]
    cos, sin = np.cos(c), np.sin(c)
    return a * cos ** 2 + b * sin ** 2, a * sin ** 2 + b * cos ** 2, (a - b) * cos * sin


def probiou(boxes: np.ndarray, eps: float = 1e-7) -> np.ndarray:
    """Pairwise probabilistic IoU of xywhr boxes (ultralytics.utils.metrics.batch_probiou)."""
    x1, y1 = boxes[:, 0:1], boxes[:, 1:2]
    x2, y2 = boxes[None, :, 0], boxes[None, :, 1]
    a, b, c = _covariance(boxes)
    a1, b1, c1 = a[:, None], b[:, None], c[:, None]
    a2, b2, c2 = a[None], b[None], c[None]
    denom = (a1 + a2) * (b1 + b2) - (c1 + c2) ** 2
    t1 = ((a1 + a2) * (y1 - y2) ** 2 + (b1 + b2) * (x1 - x2) ** 2) / (denom + eps) * 0.25
    t2 = ((c1 + c2) * (x2 - x1) * (y1 - y2)) / (denom + eps) * 0.5
    t3 = np.log(denom / (4 * np.sqrt(np.clip(a1 * b1 - c1 ** 2, 0, None) * np.clip(a2 * b2 - c2 ** 2, 0, None)) + eps)
                + eps) * 0.5
    bd = np.clip(t1 + t2 + t3, eps, 100.0)
    return 1 - np.sqrt(1.0 - np.exp(-bd) + eps)


def rotated_nms(boxes: np.ndarray, scores: np.ndarray, iou: float) -> np.ndarray:
    """Fast-NMS as in ultralytics TorchNMS.fast_nms: drop a box if any higher-scoring box overlaps it."""
    if not len(boxes):
        return np.empty(0, dtype=int)
    order = np.argsort(-scores, kind="stable")
    ious = np.triu(probiou(boxes[order]), k=1)
    return order[(ious > iou).sum(0) <= 0]


def xywhr_to_corners(box: np.ndarray) -> np.ndarray:
    """ultralytics.utils.ops.xywhr2xyxyxyxy for one box -> (4, 2)."""
    x, y, w, h, angle = box
    cos, sin = np.cos(angle), np.sin(angle)
    vec1 = np.array([w / 2 * cos, w / 2 * sin])
    vec2 = np.array([-h / 2 * sin, h / 2 * cos])
    ctr = np.array([x, y])
    return np.stack([ctr + vec1 + vec2, ctr + vec1 - vec2, ctr - vec1 - vec2, ctr - vec1 + vec2])


def label_line(d: Detection, orig_shape) -> str:
    """One YOLO OBB label row: class and the 4 corners normalised to the image size."""
    corners = xywhr_to_corners(d.xywhr)
    corners[:, 0] /= orig_shape[1]
    corners[:, 1] /= orig_shape[0]
    values = (d.cls, *corners.reshape(-1).tolist())
    return ("%g " * len(values)).rstrip() % values
