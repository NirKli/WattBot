import csv
import io
import zipfile
from datetime import datetime
from unittest.mock import patch, MagicMock

from bson import ObjectId

from backend.services.export_training_data import format_like, is_corrected, relabel, build_training_zip

NAMES = {0: '.', 1: '0', 2: '1', 3: '2', 4: '3', 5: '4', 6: '5', 7: '6', 8: '7', 9: '8', 10: '9'}
CLASS_IDS = {v: k for k, v in NAMES.items()}

# Boxes written out of order (as YOLO does); x-centres are 0.1, 0.3, 0.2 -> reading order "5", "2", "1" by x.
LABEL = (
    "6 0.05 0.4 0.15 0.4 0.15 0.6 0.05 0.6\n"
    "3 0.25 0.4 0.35 0.4 0.35 0.6 0.25 0.6\n"
    "2 0.15 0.4 0.25 0.4 0.25 0.6 0.15 0.6\n"
)


def conf(text):
    return [{"char": c, "conf": 0.9} for c in text]


def test_format_like_matches_model_layout():
    assert format_like(5719.2, "005718.13") == "005719.20"
    assert format_like(512, "0511") == "0512"
    assert format_like(51.5, "0511") is None          # decimals the model never saw
    assert format_like(123456, "0511") is None        # more digits than boxes
    assert format_like(5, "") is None


def test_is_corrected():
    assert is_corrected({"conf_array": conf("511"), "total_kwh_consumed": 521.0})
    assert not is_corrected({"conf_array": conf("0511"), "total_kwh_consumed": 511.0})
    assert not is_corrected({"conf_array": conf("5.1.1"), "total_kwh_consumed": 511.0})


def test_relabel_rewrites_classes_left_to_right():
    out = relabel(LABEL, "529", CLASS_IDS).splitlines()
    assert [line.split()[0] for line in out] == ["6", "3", "10"]
    assert out[0].split()[1:] == LABEL.splitlines()[0].split()[1:]
    assert out[2].split()[1:] == LABEL.splitlines()[1].split()[1:]   # right-most box


def test_relabel_rejects_wrong_box_count():
    assert relabel(LABEL, "5290", CLASS_IDS) is None


def make_db(docs):
    collection = MagicMock()
    collection.find.return_value.sort.return_value = docs
    db = MagicMock()
    db.__getitem__.return_value = collection
    return db


def doc(read, total, label=True):
    return {
        "_id": ObjectId(), "date": datetime(2026, 11, 1), "conf_array": conf(read), "total_kwh_consumed": total,
        "original_file": ObjectId(), "file_name": "meter.jpg", "file_label_name": ObjectId() if label else None,
    }


@patch("backend.services.export_training_data.load_class_names", return_value=NAMES)
@patch("backend.services.export_training_data.get_file_from_db")
@patch("backend.services.export_training_data.get_db")
def test_build_training_zip(mock_db, mock_file, _names):
    fixable = doc("512", 529.0)                 # same digit count -> relabelled
    unfixable = doc("512", 5129.0)              # model missed a digit -> manual annotation
    untouched = doc("530", 530.0)               # not corrected -> skipped
    mock_db.return_value = make_db([fixable, unfixable, untouched])
    mock_file.side_effect = lambda fid: LABEL.encode() if fid == fixable["file_label_name"] else b"IMG"

    data, exported = build_training_zip()

    assert exported == 2
    archive = zipfile.ZipFile(io.BytesIO(data))
    names = set(archive.namelist())
    assert f"images/{fixable['_id']}.jpg" in names
    assert f"labels/{fixable['_id']}.txt" in names
    assert f"needs_annotation/{unfixable['_id']}.jpg" in names
    assert not any(str(untouched["_id"]) in n for n in names)
    assert {"data.yaml", "manifest.csv", "README.txt"} <= names
    assert [l.split()[0] for l in archive.read(f"labels/{fixable['_id']}.txt").decode().splitlines()] == ["6", "3", "10"]
    rows = list(csv.DictReader(io.StringIO(archive.read("manifest.csv").decode())))
    assert {r["status"] for r in rows} == {"labelled", "needs_annotation"}


@patch("backend.services.export_training_data.load_class_names", return_value=NAMES)
@patch("backend.services.export_training_data.get_file_from_db", return_value=b"IMG")
@patch("backend.services.export_training_data.get_db")
def test_build_training_zip_all_scope_includes_uncorrected(mock_db, _file, _names):
    mock_db.return_value = make_db([doc("530", 530.0, label=False)])
    assert build_training_zip("all")[1] == 1
    assert build_training_zip("corrected")[1] == 0


@patch("backend.services.export_training_data.get_db")
def test_training_data_summary(mock_db):
    from backend.services.export_training_data import training_data_summary
    docs = [doc("512", 529.0), doc("512", 5129.0), doc("530", 530.0), {**doc("512", 529.0), "original_file": None}]
    mock_db.return_value.__getitem__.return_value.find.return_value = docs
    assert training_data_summary() == {"corrected": 2, "ready": 1, "needs_annotation": 1}


@patch("backend.services.export_training_data.load_class_names", return_value=NAMES)
@patch("backend.services.export_training_data.get_file_from_db", return_value=b"IMG")
@patch("backend.services.export_training_data.get_db")
def test_zip_readme_explains_how_to_share(mock_db, _file, _names):
    mock_db.return_value = make_db([doc("512", 5129.0)])
    readme = zipfile.ZipFile(io.BytesIO(build_training_zip()[0])).read("README.txt").decode()
    assert "issues/new?template=training-data.yml" in readme
