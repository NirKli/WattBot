# ⚡️ WattBot – Electricity Meter Reading Assistant

![Upload UI](screenshots/upload-ui.png)

[![Build Backend](https://img.shields.io/github/actions/workflow/status/NirKli/WattBot/build-backend.yml?branch=main&label=Backend%20Build&style=flat-square)](https://github.com/NirKli/WattBot/actions/workflows/build-backend.yml)
[![Build Frontend](https://img.shields.io/github/actions/workflow/status/NirKli/WattBot/build-frontend.yml?branch=main&label=Frontend%20Build&style=flat-square)](https://github.com/NirKli/WattBot/actions/workflows/build-frontend.yml)
[![Coverage Status](https://coveralls.io/repos/github/NirKli/WattBot/badge.svg?branch=main)](https://coveralls.io/github/NirKli/WattBot?branch=main)
![License](https://img.shields.io/github/license/NirKli/WattBot?style=flat-square)
![Release](https://img.shields.io/github/v/release/NirKli/WattBot?style=flat-square)
[![WattBot Pulls](https://img.shields.io/docker/pulls/nirkli/wattbot?label=WattBot%20Pulls&style=flat-square)](https://hub.docker.com/r/nirkli/wattbot)
[![WattBot UI Pulls](https://img.shields.io/docker/pulls/nirkli/wattbot-ui?label=WattBot%20UI%20Pulls&style=flat-square)](https://hub.docker.com/r/nirkli/wattbot-ui)


WattBot is a full-stack web application that lets you upload images of electricity meters and automatically extract
readings using a custom-trained YOLO model.  
The project includes a Python FastAPI backend and a React frontend with support for dark mode, currency selection, and
price tracking.

---

## 🚀 Features

- 📸 Upload electricity meter images
- 🔍 Detect digital readings using a trained YOLO model
- 🌙 Dark mode support
- 💰 Track electricity prices and consumption history
- ⚠️ Flags suspicious readings (uncertain digits, meter going backwards, usage spikes) so you can fix them on the spot
- 🧠 Share your corrected readings in two clicks to help the model read meters like yours
- 🛠 Built with FastAPI (Python) and React + Material UI
- 🐳 Easy deployment via Docker

---

## 🧠 Tech Stack

- **Frontend:** React, Material UI, TypeScript
- **Backend:** FastAPI, Python 3.15, Uvicorn, Pydantic
- **Machine Learning:** YOLO26s-obb (custom-trained on real electricity meter data)
- **Database:** MongoDB
- **Containerization:** Docker, Docker Compose
- **CI/CD:** GitHub Actions

---

## 📦 Installation

### 🔧 Prerequisites
- [Docker](https://www.docker.com/) & [Docker Compose](https://docs.docker.com/compose/install/)

### 🛠️ Steps

1. **Create a new folder** and save the contents of `docker-compose.yml` from this repo into a file named
   `docker-compose.yml`.

2. **Open a terminal in that folder** and run:

```bash
docker compose pull
docker compose up -d
```

3. **Navigate to the app:**

- Frontend UI: [http://localhost:80](http://localhost:80)
- Backend API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

If you're deploying on a remote server, replace `localhost` with your server's IP (e.g., http://123.123.123.123).


## ⚠️ Model Accuracy Note

The YOLO model was trained on a limited dataset of real electricity meters. If your meter's layout or font style is significantly different, the reading might be misinterpreted.
WattBot helps you catch those mistakes, and you can help fix them for everyone. See below.

## ✅ Checking and correcting readings

After every upload, WattBot checks the result and opens a **"Please check this reading"** window when something looks off:

| Warning | What it means |
|---|---|
| The model wasn't sure about some digits | Those digits are highlighted. Compare them with your meter. |
| Lower than your previous reading | A meter can't go backwards, so a digit was almost certainly misread. |
| Different number of digits than last time | A digit was probably missed or added. |
| Usage is several times your recent average | Either an unusual month, or a misread. Worth a quick look. |

In that window you can:
- **Keep as is**: the reading was right.
- **Save correction**: type the number your meter actually shows.
- **Delete & retake**: remove it and upload a clearer photo.

You can also fix any reading later from **Consumption History → ✏️ Edit**.

## 🧠 Help improve the model

Every reading you correct becomes an example the model can learn from. Sharing them takes two clicks and no technical
knowledge:

1. In WattBot, open **Consumption History → Export → Help improve WattBot…**
2. Click **Download ZIP**, then **Open the sharing form**, drag the ZIP into the form and submit it
   (you'll need a free GitHub account).

That's all. The maintainers retrain the model with the shared photos, and the improved model ships in a future
WattBot release. You get it with your normal update (`docker compose pull && docker compose up -d`).

**What's in the ZIP:** only the meter photos you corrected, plus the numbers you corrected them to. Shared photos are
public, so make sure they show nothing but the meter.

Maintainers: see [docs/retraining.md](docs/retraining.md) for how to turn shared ZIPs into a new model.

---

## 🌐 Local Development

### 🔧 Prerequisites

Make sure you have the following installed on your machine:

- [Python 3.13+](https://www.python.org/downloads/) (the Docker image and CI use 3.15)
- [Node.js 20.19+](https://nodejs.org/)
- [Docker](https://www.docker.com/) & [Docker Compose](https://docs.docker.com/compose/)

### 🧠 Backend (API)

Runs on [http://localhost:8000](http://localhost:8000)

```bash
pip install -r requirements.txt
# once, and after every model change: convert models/best.pt to models/best.onnx
# (separate Python 3.14 venv: pip install -r requirements-model.txt)
python scripts/export_onnx.py
uvicorn backend.main:app --reload
```

Swagger UI available at: [http://localhost:8000/docs](http://localhost:8000/docs)

### 🌍 Frontend (React)

Runs on [http://localhost:5173](http://localhost:5173)

```bash
cd frontend
npm install
npm run dev
```

The dev server automatically proxies API requests to the backend at `http://localhost:8000` — no extra configuration needed.

> **Pointing to a different backend?** Create `frontend/.env.local` with `VITE_API_URL=http://your-backend-url:8000`. This file is gitignored.

---

## 🔍 API Documentation

FastAPI automatically generates interactive API docs:

- [Swagger UI](http://localhost:8000/docs) – Try out endpoints directly from the browser
- [ReDoc](http://localhost:8000/redoc) – Clean reference-style documentation

---

## 📄 License

This project is licensed under the MIT License – see the [LICENSE](./LICENSE) file for details.
