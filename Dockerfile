FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/opt/hf

WORKDIR /app

# CPU-only torch first, so sentence-transformers doesn't pull the CUDA build (several GB).
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0
COPY requirements.txt .
RUN pip install -r requirements.txt

# Bake the embedding model into the image, so a cold start doesn't download it again.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
ENV HF_HUB_OFFLINE=1

COPY api ./api
COPY core ./core
COPY web/dist ./web/dist

# Cloud Run passes the port in PORT (8080 by default).
CMD exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8080}
