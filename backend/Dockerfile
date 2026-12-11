FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EASYOCR_MODULE_PATH=/root/.EasyOCR

WORKDIR /app

# System libraries required by OpenCV, Pillow, and pyzbar
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libzbar0 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download EasyOCR English weights (~200 MB) into the image layer
# so the first inspector image upload does not stall at runtime
RUN python -c "import easyocr; easyocr.Reader(['en'], gpu=False, verbose=False)"

# Copy backend source code
COPY . .

RUN mkdir -p uploads certs

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
