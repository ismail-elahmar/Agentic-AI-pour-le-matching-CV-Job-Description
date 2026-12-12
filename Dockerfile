
# ==========================================
# 1. Image Python
# ==========================================
FROM python:3.12-slim

# ==========================================
# 2. Répertoire de travail
# ==========================================
WORKDIR /app

# ==========================================
# 3. Installation Tesseract OCR
# ==========================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-ara \
    tesseract-ocr-fra \
    && rm -rf /var/lib/apt/lists/*

# ==========================================
# 4. Installation des dépendances Python
# ==========================================
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# ==========================================
# 5. Copie du code Backend
# ==========================================
COPY . .

# ==========================================
# 6. Répertoires de données
# ==========================================
RUN mkdir -p /app/data /app/storage

# ==========================================
# 7. Variables Python
# ==========================================
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# ==========================================
# 8. Port FastAPI
# ==========================================
EXPOSE 8000

# ==========================================
# 9. Démarrage FastAPI
# ==========================================
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
