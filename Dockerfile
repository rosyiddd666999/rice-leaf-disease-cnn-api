# Menggunakan base image Python yang stabil dan ringan
FROM python:3.11-slim

# Mengatur variabel lingkungan agar Python tidak menulis file .pyc ke disk 
# dan tidak menyangga (buffer) stdout/stderr untuk log yang lebih real-time
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Mengatur direktori kerja di dalam kontainer
WORKDIR /app

# Menginstal dependensi sistem jika proyek membutuhkan library tambahan (misalnya untuk OpenCV/image processing jika ada)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Menyalin file requirements.txt terlebih dahulu agar bisa memanfaatkan caching Docker
COPY requirements.txt .

# Menginstal semua dependensi Python
RUN pip install --no-cache-dir -r requirements.txt

# Menyalin seluruh kode proyek ke dalam direktori kerja kontainer
COPY . .

# Unduh model ONNX saat build jika belum ada di build context.
ARG MODEL_URL="https://huggingface.co/roosyid66/rice-leaf-model/resolve/main/MobileNetV2_RiceLeaf.onnx"
RUN if [ ! -f MobileNetV2_RiceLeaf.onnx ] && [ -n "$MODEL_URL" ]; then \
        curl -L "$MODEL_URL" -o MobileNetV2_RiceLeaf.onnx; \
    fi

# Menentukan port yang akan digunakan di dalam kontainer (ganti jika Anda menggunakan port lain selain 8000)
EXPOSE 8000

# Healthcheck memakai endpoint liveness (tidak butuh model/DB).
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

# Perintah untuk menjalankan API menggunakan Uvicorn (Sesuaikan 'main:app' dengan file entrypoint Anda)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
