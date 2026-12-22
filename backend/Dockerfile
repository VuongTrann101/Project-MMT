FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    YOLO_CONFIG_DIR=/tmp/Ultralytics \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    PORT=8000 \
    MODEL_NAME=yolo11n.pt

# Minimal OS libs for OpenCV, H.264 video transcoding (ffmpeg), and network inspection (ss)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libglib2.0-0 \
    libgl1 \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Leverage Docker layer cache: install dependencies before copying source code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y opencv-python \
    && pip install --no-cache-dir --force-reinstall opencv-python-headless==4.11.0.86

# Pre-download YOLO nano weights into image so startup/cold-start needs zero weight download
RUN python -c "from ultralytics import YOLO; YOLO('yolo11n.pt')"

# Copy application source
COPY app ./app

# Create non-root user and transfer ownership
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /tmp/yolo_mmt_results /tmp/Ultralytics \
    && chown -R appuser:appuser /app /tmp/yolo_mmt_results /tmp/Ultralytics

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
