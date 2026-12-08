# API and agent service. The image holds the code, configs and prompts; the published Parquet
# tables are mounted read-only at /srv/data/processed and run logs go to a volume at
# /srv/outputs (see docker-compose.yml). The agent reads configs/ and data/ relative to /srv.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/srv/.cache/huggingface
WORKDIR /srv

# CPU-only PyTorch for the catalogue embedding model (the VM has no GPU); the default wheel
# would pull several GB of CUDA libraries.
ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu
RUN python -m pip install --index-url "${TORCH_INDEX_URL}" torch

COPY requirements.txt ./
RUN python -m pip install -r requirements.txt

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY app ./app
COPY configs ./configs
COPY data/README.md data/MANIFEST.md ./data/
RUN python -m pip install --no-deps -e . && mkdir -p data/processed outputs

# The deployed commit, shown by GET /status (set by deployment/deploy.sh).
ARG GIT_COMMIT=unknown
ENV GIT_COMMIT=${GIT_COMMIT}

EXPOSE 8000
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
