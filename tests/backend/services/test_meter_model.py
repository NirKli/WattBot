import numpy as np

from backend.services.meter_model import (
    Detection,
    MeterModel,
    label_line,
    probiou,
    rotated_nms,
    scale_xywh,
)


def boxes(*rows):
    return np.array(rows, dtype=np.float32)


def bare_model(names=None):
    """A MeterModel without a network, for testing the pre/post-processing."""
    model = MeterModel.__new__(MeterModel)
    model.names = names or {0: "0", 1: "1", 2: "."}
    model.stride = 32
    return model


def raw_output(rows, nc):
    """Build the raw (4 + nc + 1, anchors) output: (x, y, w, h, class, score, angle) per anchor."""
    out = np.zeros((4 + nc + 1, len(rows)), dtype=np.float32)
    for i, (x, y, w, h, cls, score, angle) in enumerate(rows):
        out[:4, i] = x, y, w, h
        out[4 + cls, i] = score
        out[-1, i] = angle
    return out


def test_probiou_is_one_for_identical_boxes_and_zero_for_distant_ones():
    ious = probiou(boxes([100, 100, 40, 80, 0.3], [100, 100, 40, 80, 0.3], [900, 900, 40, 80, 0.3]))
    assert ious[0, 1] > 0.99
    assert ious[0, 2] < 0.01


def test_rotated_nms_drops_a_lower_scoring_overlapping_box():
    b = boxes([100, 100, 40, 80, 0], [102, 101, 40, 80, 0], [400, 100, 40, 80, 0])
    keep = rotated_nms(b, np.array([0.8, 0.9, 0.7], dtype=np.float32), 0.5)
    assert keep.tolist() == [1, 2]  # highest score first, the overlapped 0.8 box is gone


def test_rotated_nms_handles_no_boxes():
    assert rotated_nms(np.empty((0, 5), np.float32), np.empty(0, np.float32), 0.5).tolist() == []


def test_scale_xywh_undoes_the_letterbox():
    # a 2268x4032 portrait photo is letterboxed to 736x1280: scaled by 1280/4032, padded 8 px left and right
    out = scale_xywh(boxes([368, 640, 32, 64, 0.1]), (1280, 736), (4032, 2268))
    np.testing.assert_allclose(out[0], [1134, 2016, 100.8, 201.6, 0.1], rtol=1e-3)


def test_label_line_is_yolo_obb_format():
    d = Detection(xywhr=boxes([50, 25, 20, 10, 0])[0], conf=0.9, cls=3, name="3")
    assert label_line(d, (50, 100)) == "3 0.6 0.6 0.6 0.4 0.4 0.4 0.4 0.6"


def test_preprocess_letterboxes_to_a_stride_aligned_rectangle():
    blob, shape = bare_model()._preprocess(np.zeros((4032, 2268, 3), np.uint8))
    assert shape == (1280, 736)
    assert blob.shape == (1, 3, 1280, 736) and blob.dtype == np.float32
    assert np.isclose(blob[0, 0, 0, 0], 114 / 255)  # padding colour


def test_postprocess_is_class_aware_and_applies_the_confidence_threshold():
    model = bare_model()
    pred = raw_output([
        (100, 100, 40, 80, 0, 0.95, 0.0),
        (101, 100, 40, 80, 0, 0.90, 0.0),  # same class, overlapping: suppressed
        (100, 100, 40, 80, 1, 0.80, 0.0),  # other class, same place: kept
        (300, 100, 40, 80, 2, 0.40, 0.0),  # below the threshold
    ], nc=3)
    dets = model._postprocess(pred, (1280, 736), (1280, 736), conf_thres=0.5)
    assert [(d.name, round(d.conf, 2)) for d in dets] == [("0", 0.95), ("1", 0.8)]
    assert dets[0].x_center == 100
