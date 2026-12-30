"""Convert models/best.pt into the files the backend loads at runtime.

Writes models/best.onnx (the network, run with OpenCV DNN) and models/best.json
(class names and stride, which OpenCV cannot read from the ONNX metadata).

The Docker build runs this automatically. Run it yourself only to start the
backend outside Docker after changing models/best.pt:

    pip install -r requirements-model.txt   # Python 3.14 (onnxruntime has no 3.15 wheel yet)
    python scripts/export_onnx.py
"""

import json
import os
import sys

from ultralytics import YOLO

IMGSZ = 1280


def main(weights: str = "models/best.pt") -> None:
    model = YOLO(weights)
    # dynamic=True keeps the input size flexible so the backend can letterbox to the
    # smallest stride-aligned rectangle, exactly like ultralytics' rect inference
    onnx_path = model.export(format="onnx", dynamic=True, imgsz=IMGSZ)
    meta = {"names": model.names, "stride": int(model.model.stride.max()), "imgsz": IMGSZ}
    json_path = os.path.splitext(onnx_path)[0] + ".json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"wrote {onnx_path} and {json_path}")


if __name__ == "__main__":
    main(*sys.argv[1:])
