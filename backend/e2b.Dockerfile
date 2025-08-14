FROM e2bdev/code-interpreter:latest

# Install CPU-only PyTorch and required libs
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir transformers tqdm numpy sentencepiece chromadb

# Sensible CPU defaults
ENV OMP_NUM_THREADS=2 \
    TOKENIZERS_PARALLELISM=false

# Prefetch HF model to avoid first-run download latency
RUN python - <<'PY'
from transformers import AutoTokenizer, AutoModel
m='dangvantuan/vietnamese-document-embedding'
AutoTokenizer.from_pretrained(m)
AutoModel.from_pretrained(m)
print('Model cached:', m)
PY

# You can use most Debian-based base images
FROM ubuntu:22.04

# Install dependencies and customize sandbox
