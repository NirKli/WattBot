# Retraining the model with shared training data

This guide is for **maintainers**. End users never need it: they share a ZIP from the app
(**Consumption History → Export → Help improve WattBot…**) through the
[training data issue form](https://github.com/NirKli/WattBot/issues/new?template=training-data.yml), and receive the
improved model with a normal WattBot update.

Training needs a machine with an NVIDIA GPU (`scripts/train_model.py` uses `device=0`). Don't train on the Raspberry
Pi.

## 1. Collect the ZIPs

Shared ZIPs arrive as issues labelled `training-data`. For each one:

1. Download the ZIP from the issue and unzip it.
2. **Check the photos** in `images/` and `needs_annotation/`. Remove any that show more than the meter (people,
   documents, addresses).
3. Skim `manifest.csv`: `model_read` is what the model saw, `corrected_value` is what the user says the meter shows.
   Drop rows where the correction looks like a typo.

ZIP layout:

```
images/              photos with corrected labels, ready to train on
labels/              YOLO OBB labels, one .txt per image (class x1 y1 x2 y2 x3 y3 x4 y4, normalised)
needs_annotation/    photos where the model missed or added a digit; these need boxes drawn by hand
manifest.csv         id, date, model_read, corrected_value, status
data.yaml            class names (same 11 classes as digits-detection/data.yaml)
```

Files are named by reading ID, so ZIPs from different users never collide.

## 2. Label the `needs_annotation/` photos

These photos have no usable boxes because the model found the wrong number of characters. Draw one **rotated box per
character** (digits and the decimal point) in any tool that exports **Ultralytics YOLO OBB** format (Roboflow and
CVAT both do). Use the class order from `data.yaml`:

| class | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| char | `.` | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` |

The correct value for each photo is in `manifest.csv`. Put the finished image and `.txt` into the ZIP's `images/` and
`labels/`.

## 3. Add them to the dataset

Add the new examples to the **training split only**:

```bash
cp <unzipped>/images/* digits-detection/images/train/
cp <unzipped>/labels/* digits-detection/labels/train/
rm -f digits-detection/labels/*.cache        # force Ultralytics to rescan
```

Keep `val/` and `test/` unchanged, so the new model is scored on the same photos as the old one and the numbers are
comparable. (Optionally add a few new photos to `val/` too, if a new meter type shows up often.)

`scripts/rotate_image.py` can generate extra augmented copies if you only have a handful of photos of a new meter type.

## 4. Train

Training needs the model tooling (Python 3.14): `pip install -r requirements-model.txt`. The backend itself no longer
ships torch or ultralytics; it runs an ONNX export of `models/best.pt` with OpenCV.

Full retrain (same settings as the shipped model):

```bash
python scripts/train_model.py
```

Quicker fine-tune from the current model, often enough when adding a small batch of photos:

```bash
yolo obb train data=digits-detection/data.yaml model=models/best.pt imgsz=1280 epochs=50 batch=12 name=lcd_finetune
```

Weights are written to `runs/obb/<name>/weights/best.pt`.

## 5. Compare against the current model

Run both models on the untouched test split:

```bash
yolo obb val data=digits-detection/data.yaml split=test imgsz=1280 model=models/best.pt
yolo obb val data=digits-detection/data.yaml split=test imgsz=1280 model=runs/obb/<name>/weights/best.pt
```

Ship the new model only if `mAP50-95` is at least as good, and check it against the newly shared photos as well (they
should now read correctly).

## 6. Ship it

1. Copy the new weights to `models/best.pt`. The Docker build converts it to `models/best.onnx` (`scripts/export_onnx.py`);
   run that script yourself only if you start the backend outside Docker.
2. Add a `CHANGELOG.md` entry, e.g. `feat(model): retrain with N community photos (+X mAP50-95)`.
3. Release as usual. The backend image bundles the exported model, so users get the new model with
   `docker compose pull && docker compose up -d`.
4. Thank the contributors and close their `training-data` issues.
