# API and agent service. The image holds the code, configs, prompts and the catalogue retrieval
# model; the published Parquet tables are mounted read-only at /srv/data/processed and run logs
# go to a volume at /srv/outputs (see docker-compose.yml). The agent reads configs/ and data/
# relative to /srv.
#
# Reproducibility: Python 3.13 and every package at the version of requirements.lock.txt (the
# environment of the evaluation runs), installed with the lock as constraints.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf
WORKDIR /srv

# CPU-only PyTorch at the locked version (the VM has no GPU); the default wheel would pull
# several GB of CUDA libraries.
COPY requirements.txt requirements.lock.txt ./
ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu
RUN python -m pip install --index-url "${TORCH_INDEX_URL}" \
        "$(grep -E '^torch==' requirements.lock.txt)" \
    && python -m pip install -r requirements.txt -c requirements.lock.txt

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY app ./app
COPY configs ./configs
COPY data/README.md data/MANIFEST.md ./data/
RUN python -m pip install --no-deps -e . && mkdir -p data/processed outputs

# The catalogue embedding model at the pinned revision, inside the image: the container never
# downloads it at run time (on 9 December a failed first download left the VM on the lexical
# fallback). Offline from here on.
RUN python -c "from sentence_transformers import SentenceTransformer; \
from analyst.retrieval.hybrid import EMBED_MODEL, EMBED_REVISION; \
SentenceTransformer(EMBED_MODEL, revision=EMBED_REVISION, device='cpu')"
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1

# The deployed commit, shown by GET /status (set by deployment/deploy.sh and the CI workflow).
ARG GIT_COMMIT=unknown
ENV GIT_COMMIT=${GIT_COMMIT}

EXPOSE 8000
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
