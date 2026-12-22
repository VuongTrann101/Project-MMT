# Stage 1: Export official Ultralytics pretrained yolo11n.pt -> yolo11n.onnx
FROM python:3.11-slim AS exporter

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    YOLO_CONFIG_DIR=/tmp/Ultralytics

WORKDIR /export

RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu \
    torch==2.6.0+cpu \
    torchvision==0.21.0+cpu \
    ultralytics==8.3.111 \
    onnx>=1.16.0 \
    && pip uninstall -y opencv-python \
    && pip install --no-cache-dir opencv-python-headless==4.11.0.86 \
    && python -c "from ultralytics import YOLO; YOLO('yolo11n.pt').export(format='onnx', imgsz=640, opset=17, simplify=False)"

# Stage 2: Lightweight CPU runtime (~110MB RAM peak, fits safely in Render Free 512MB)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    PORT=8000 \
    MODEL_NAME=yolo11n.pt

# Minimal OS libs for OpenCV headless, H.264 video transcoding (ffmpeg), and network inspection (ss)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libglib2.0-0 \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Leverage Docker layer cache: install runtime dependencies before copying source code
COPY requirements-runtime.txt .
RUN pip install --no-cache-dir -r requirements-runtime.txt

# Copy exported Ultralytics YOLO11n ONNX model from Stage 1
COPY --from=exporter /export/yolo11n.onnx /app/yolo11n.onnx

# Copy application source
COPY app ./app

# Create non-root user and transfer ownership
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /tmp/yolo_mmt_results \
    && chown -R appuser:appuser /app /tmp/yolo_mmt_results

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
