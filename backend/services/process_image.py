import os
import shutil
from datetime import datetime

from starlette.datastructures import UploadFile
from ultralytics import YOLO

from backend.services.crud import crud_files, crud_monthly_consumption
from backend.services.exception.ResultIsAlreadyExistsException import ResultIsAlreadyExistsException
from backend.services.exception.ResultIsNotFoundException import ResultIsNotFoundException
from backend.services.model.MonthlyConsumption import MonthlyConsumption
from backend.services.reading_checks import check_reading

DETECT_FOLDER = "runs/obb/predict/"


class ProcessImage:
    def __init__(self):
        self.model = YOLO("models/best.pt")

    def process_image(self, file: UploadFile):
        cleanup("", DETECT_FOLDER)
        temp_file_path = f"temp_{file.filename}"
        with open(temp_file_path, "wb") as temp_file:
            shutil.copyfileobj(file.file, temp_file)

        results = self.model(temp_file_path, save=True, rect=True, save_txt=True, imgsz=1280, conf=0.5)

        detections = []
        for box in results[0].obb:
            cls = int(box.cls.item())
            conf = float(box.conf.item())
            label = self.model.names[cls]
            x_center = box.xywhr[0][0].item()
            detections.append((x_center, label, conf))

        detections.sort(key=lambda x: x[0])

        output = ''.join([lbl for _, lbl, _ in detections])
        with_conf = ' '.join([f"{lbl}:{conf:.2f}" for _, lbl, conf in detections])

        conf_arry = []
        score_avg = 0
        for _, lbl, conf in detections:
            conf_arry.append({"char": str(lbl), "conf": float(conf)})
            score_avg += conf
        score_avg /= len(detections) if conf_arry else 0.0

        try:
            output = float(output)
        except ValueError:
            cleanup(temp_file_path, DETECT_FOLDER)
            raise ResultIsNotFoundException()

        previous_totals = crud_monthly_consumption.get_previous_totals_from_db()
        if previous_totals and previous_totals[-1] == output:
            # Same photo / same reading uploaded twice: reject before storing any files.
            cleanup(temp_file_path, DETECT_FOLDER)
            raise ResultIsAlreadyExistsException()
        warnings = check_reading(output, conf_arry, previous_totals)

        print("Predicted Number:", float(output))
        print("Digits with Confidence:", with_conf)

        monthly_consumption = MonthlyConsumption(
            modified_date=datetime.now(),
            date=datetime.now(),
            total_kwh_consumed=float(output),
            price=0.0,
            original_file=crud_files.save_file_to_db(temp_file_path, file.filename),
            file_name=file.filename,
            label_file=crud_files.save_file_to_db(
                DETECT_FOLDER + temp_file_path.replace(extract_file_name_type(temp_file_path)[1], ".jpg"),
                temp_file_path.replace(extract_file_name_type(temp_file_path)[1], ".jpg")),
            file_label_name=crud_files.save_file_to_db(
                DETECT_FOLDER + "labels/" + temp_file_path.replace(extract_file_name_type(temp_file_path)[1], ".txt"),
                temp_file_path.replace(extract_file_name_type(temp_file_path)[1], ".txt")),
            conf_array = conf_arry,
            score=score_avg)


        monthly_consumption_id = crud_monthly_consumption.save_monthly_consumption_to_db(monthly_consumption)

        cleanup(temp_file_path, DETECT_FOLDER)

        saved = crud_monthly_consumption.get_monthly_consumption_from_db(monthly_consumption_id)
        saved.warnings = warnings
        return saved


def extract_file_name_type(file_name):
    file_name, file_type = os.path.splitext(file_name)
    return file_name, file_type


def cleanup(temp_file_path, directory):
    if os.path.exists(temp_file_path):
        os.remove(temp_file_path)
    if os.path.exists(directory):
        shutil.rmtree(directory)
