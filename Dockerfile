# Stage 1: convert models/best.pt to ONNX (+ class names). The result is the same for every
# target architecture, so this runs once on the build machine's own platform.
FROM --platform=$BUILDPLATFORM python:3.14-slim AS model

WORKDIR /build

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    YOLO_AUTOINSTALL=false

COPY requirements.txt requirements-model.txt ./

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --root-user-action=ignore -r requirements-model.txt && \
    # ultralytics pulls the full opencv-python, which needs X11 libraries; use the headless build
    pip uninstall -y opencv-python && \
    pip install --root-user-action=ignore --no-deps --force-reinstall \
        "$(grep -i '^opencv-python-headless==' requirements.txt)"

COPY models/best.pt models/
COPY scripts/export_onnx.py scripts/
RUN python scripts/export_onnx.py

# Stage 2: runtime dependencies in a pip-less venv
FROM python:3.15-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .

# --no-compile skips .pyc files; Python compiles modules in memory at startup instead.
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m venv --without-pip /opt/venv && \
    pip install --root-user-action=ignore --upgrade pip && \
    pip --python /opt/venv/bin/python install --no-compile -r requirements.txt && \
    # drop bundled test suites that are never used at runtime
    find /opt/venv/lib -depth -type d -name tests -exec rm -rf {} +

# Stage 3: runtime
FROM python:3.15-slim AS runtime

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH

COPY --from=builder /opt/venv /opt/venv
COPY --from=model /build/models/best.onnx /build/models/best.json ./models/
COPY backend ./backend

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
