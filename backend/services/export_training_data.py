"""Export user-corrected readings as a YOLO OBB dataset for retraining.

Every reading keeps the model's original per-digit output in ``conf_array``.
When the user later edits the reading, the stored total no longer matches what
the model read, which makes that image a labelled example of a mistake. If the
model found the right number of characters, the saved label boxes are reused
with their classes rewritten to the corrected value; otherwise the image is put
aside under ``needs_annotation/`` to be boxed by hand.
"""

import csv
import io
import os
import zipfile

from bson import ObjectId

from backend.services.crud.crud_files import get_file_from_db
from backend.services.db_client import get_db
from backend.services.reading_checks import predicted_text

MODEL_PATH = "models/best.pt"
NEW_ISSUE_URL = "https://github.com/NirKli/WattBot/issues/new?template=training-data.yml"

ZIP_README = f"""WattBot training data
=====================

These are the meter photos WattBot misread and that you corrected.
Sharing them helps the next WattBot version read meters like yours correctly.

How to share (no technical steps needed):
  1. Open {NEW_ISSUE_URL}
  2. Drag this ZIP file into the issue and submit it.
     (Needs a free GitHub account. The photos will be public.)

What's inside:
  images/ + labels/   photos with the corrected digits already marked, ready to train on
  needs_annotation/   photos where the model missed or added a digit; the maintainers will mark these
  manifest.csv        for each photo: what the model read and the value you corrected it to
  data.yaml           dataset settings for the YOLO training tools

For maintainers: see docs/retraining.md in the WattBot repository.
"""


def load_class_names() -> dict[int, str]:
    from ultralytics import YOLO
    return dict(YOLO(MODEL_PATH).names)


def format_like(value: float, template: str) -> str | None:
    """Render ``value`` with the same digit layout the model read.

    format_like(5719.2, "005718.13") -> "005719.20"
    """
    if not template:
        return None
    if "." in template:
        whole, decimals = template.split(".", 1)
        text = f"{value:0{len(template)}.{len(decimals)}f}"
    else:
        if value != int(value):
            return None
        text = f"{int(value):0{len(template)}d}"
    return text if len(text) == len(template) else None


def is_corrected(doc: dict) -> bool:
    text = predicted_text(doc.get("conf_array"))
    try:
        return abs(float(text) - float(doc["total_kwh_consumed"])) > 1e-9
    except ValueError:
        return False


def relabel(label_text: str, target: str, class_ids: dict[str, int]) -> str | None:
    """Rewrite each box's class (boxes ordered left to right) to match ``target``."""
    rows = [line.split() for line in label_text.splitlines() if line.strip()]
    if len(rows) != len(target) or any(len(row) != 9 for row in rows) or any(c not in class_ids for c in target):
        return None
    rows.sort(key=lambda row: sum(float(x) for x in row[1:9:2]) / 4)
    return "\n".join(" ".join([str(class_ids[char])] + row[1:]) for char, row in zip(target, rows)) + "\n"


def training_data_summary() -> dict:
    """How many corrected readings exist, and how many can be auto-labelled.

    Cheap (no file reads): the saved label file has one box per character the
    model read, so a correction with the same character count is auto-labelled.
    """
    ready = needs_annotation = 0
    for doc in get_db()["monthly_consumptions"].find({}, {"conf_array": 1, "total_kwh_consumed": 1, "original_file": 1}):
        read = predicted_text(doc.get("conf_array"))
        if not read or not doc.get("original_file") or not is_corrected(doc):
            continue
        if format_like(float(doc["total_kwh_consumed"]), read) is not None:
            ready += 1
        else:
            needs_annotation += 1
    return {"corrected": ready + needs_annotation, "ready": ready, "needs_annotation": needs_annotation}


def _file_id(value):
    return ObjectId(str(value)) if value else None


def build_training_zip(scope: str = "corrected") -> tuple[bytes, int]:
    """Return (zip bytes, number of readings exported)."""
    class_names = load_class_names()
    class_ids = {name: idx for idx, name in class_names.items()}

    manifest = io.StringIO()
    writer = csv.writer(manifest)
    writer.writerow(["id", "date", "model_read", "corrected_value", "status"])

    buffer = io.BytesIO()
    exported = 0
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for doc in get_db()["monthly_consumptions"].find().sort("date", 1):
            read = predicted_text(doc.get("conf_array"))
            if not read or not doc.get("original_file"):
                continue
            corrected = is_corrected(doc)
            if scope == "corrected" and not corrected:
                continue

            reading_id = str(doc["_id"])
            extension = os.path.splitext(doc.get("file_name") or "")[1] or ".jpg"
            image = get_file_from_db(_file_id(doc["original_file"]))

            label = None
            target = format_like(float(doc["total_kwh_consumed"]), read)
            if target and doc.get("file_label_name"):
                label = relabel(get_file_from_db(_file_id(doc["file_label_name"])).decode(), target, class_ids)

            if label is not None:
                archive.writestr(f"images/{reading_id}{extension}", image)
                archive.writestr(f"labels/{reading_id}.txt", label)
                status = "labelled"
            else:
                archive.writestr(f"needs_annotation/{reading_id}{extension}", image)
                status = "needs_annotation"

            date = doc.get("date")
            writer.writerow([reading_id, date.strftime("%Y-%m-%d") if date else "", read,
                             doc["total_kwh_consumed"] if corrected else "", status])
            exported += 1

        names = "\n".join(f"  {idx}: '{name}'" for idx, name in sorted(class_names.items()))
        archive.writestr("data.yaml", f"path: .\ntrain: images\nval: images\nnames:\n{names}\n")
        archive.writestr("manifest.csv", manifest.getvalue())
        archive.writestr("README.txt", ZIP_README)

    return buffer.getvalue(), exported
