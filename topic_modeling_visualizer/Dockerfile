FROM python:3.12-slim

WORKDIR /app

# Install system deps needed by hdbscan / numba / umap
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        libgomp1 \
        git \
    && rm -rf /var/lib/apt/lists/*

# 1. App dependencies (no torch/transformers — embedding model not used at runtime)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2. BERTopic fork — no-deps to avoid pulling sentence-transformers/torch
RUN pip install --no-cache-dir --no-deps \
    "git+https://github.com/LeoBaro/BERTopic.git@3043ebb201c481c8515a10c40d1943579174bcdc"

# 4. Application source
COPY app.py core.py lib.py gdrive.py ./

EXPOSE 8501

# Disable CUDA visibility just to be safe
ENV CUDA_VISIBLE_DEVICES=""

CMD ["streamlit", "run", "app.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true", \
     "--server.fileWatcherType=none"]
