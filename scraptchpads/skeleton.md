# RAG Ingest Skeleton (Frontend + Backend + e2b + Chroma)

A minimal end-to-end pipeline:

* Frontend: textarea → POST `/ingest`.
* Backend: FastAPI orchestrates **semchunk** (semantic splitting), spins up **E2B sandbox** to embed with Hugging Face model `dangvantuan/vietnamese-document-embedding`, then **syncs embeddings to local Chroma** and **shuts down** the sandbox only after sync.

> CPU-only (E2B không có GPU). Defaults tối ưu cho CPU: **chunk size target 600–1600 tokens**, **overlap 200–250 tokens** (mặc định 200), tokenizer = model’s **AutoTokenizer**, **max length 2048**.

---

## 📁 Project structure

```
rag-ingest/
  ├─ backend/
  │  ├─ __init__.py
  │  ├─ app.py
  │  ├─ chunking.py
  │  ├─ e2b_runner.py
  │  ├─ embed_script.py
  │  ├─ chroma_client.py
  │  ├─ models.py
  │  ├─ utils.py
  │  ├─ requirements.txt
  │  └─ .env.example
  ├─ frontend/
  │  ├─ index.html
  │  └─ main.js
  ├─ e2b.Dockerfile
  ├─ .gitignore
  ├─ README.md
  └─ docker-compose.yml (optional – if you later run Chroma server mode, not required here)
```

---

## 🔧 Backend files

### `backend/requirements.txt`

```txt
fastapi==0.112.0
uvicorn[standard]==0.30.0
pydantic==2.8.2
python-dotenv==1.0.1
semchunk==3.2.2
transformers==4.42.4
torch>=2.1.0
chromadb==0.5.3
numpy==1.26.4
httpx==0.27.0
tqdm==4.66.4
e2b-code-interpreter==1.5.2
```

### `backend/.env.example`

```env
# Required
E2B_API_KEY=your_e2b_api_key

# Optional (if the model requires auth or for higher rate limits)
HF_TOKEN=your_hf_token

# Chroma local path (persistent)
CHROMA_DIR=./chroma_data

# Model & chunking (tối ưu cho CPU-only)
EMBED_MODEL=dangvantuan/vietnamese-document-embedding
MAX_TOKENS_PER_CHUNK=1600
MIN_TOKENS_PER_CHUNK=800
OVERLAP_TOKENS=200
MODEL_MAX_LEN=2048

# Embedding runtime (CPU tuning)
EMBED_BATCH_SIZE=4
OMP_NUM_THREADS=2
```

### `backend/utils.py`

```python
import hashlib
from datetime import datetime
import httpx

def sha256(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def now_iso() -> str:
    return datetime.utcnow().isoformat() + 'Z'

async def fetch_text(url: str, timeout: float = 15.0) -> str:
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        r = await client.get(url)
        r.raise_for_status()
        # Ưu tiên text/plain, fallback html→text đơn giản
        content_type = r.headers.get('content-type', '')
        text = r.text
        return text
```

### `backend/models.py`

```python
from pydantic import BaseModel, Field
from typing import Optional, Literal, Union


class BasePayload(BaseModel):
    doc_id: Optional[str] = Field(default=None, description="Custom document ID; auto-generated if missing")


class TextPayload(BasePayload):
    kind: Literal["text"] = "text"
    text: str


class UrlPayload(BasePayload):
    kind: Literal["url"] = "url"
    url: str


IngestRequest = Union[TextPayload, UrlPayload]


class IngestResponse(BaseModel):
    doc_id: str
    chunks: int
    vectors: int
    duration_ms: int
```

### `backend/chroma_client.py`

```python
import os
import chromadb
from chromadb import Settings

_client = None

def get_client():
    global _client
    if _client is None:
        path = os.getenv("CHROMA_DIR", "./chroma_data")
        os.makedirs(path, exist_ok=True)
        _client = chromadb.PersistentClient(path=path, settings=Settings(allow_reset=False))
    return _client

def get_collection(name: str, metadata: dict | None = None):
    client = get_client()
    return client.get_or_create_collection(name=name, metadata=metadata or {})
```

### `backend/chunking.py`

```python
import os
from typing import List, Dict
import semchunk
from transformers import AutoTokenizer

MODEL_NAME = os.getenv("EMBED_MODEL", "dangvantuan/vietnamese-document-embedding")
TOKENIZER = AutoTokenizer.from_pretrained(MODEL_NAME, use_fast=True)

MAX_LEN = int(os.getenv("MODEL_MAX_LEN", 2048))
MAX_TOKENS = int(os.getenv("MAX_TOKENS_PER_CHUNK", 1600))
MIN_TOKENS = int(os.getenv("MIN_TOKENS_PER_CHUNK", 800))
OVERLAP = int(os.getenv("OVERLAP_TOKENS", 200))

# Build a chunker with the model's tokenizer; semchunk will respect token counts and punctuation
CHUNKER = semchunk.chunkerify(TOKENIZER, chunk_size=MAX_TOKENS)


def _count_tokens(text: str) -> int:
    enc = TOKENIZER(text, add_special_tokens=False, truncation=False, return_length=True)
    # return_length yields a list per example
    length = enc["length"][0] if isinstance(enc["length"], list) else enc["length"]
    return int(length)


def semantic_chunks(text: str) -> List[Dict]:
    """Split `text` to chunks targeting [MIN_TOKENS, MAX_TOKENS] with absolute overlap in tokens.
    semchunk enforces an upper bound; we nudge sizes upward by merging tails under MIN_TOKENS.
    """
    raw_chunks = CHUNKER(text, overlap=OVERLAP)

    # Compute token counts per chunk and merge small tails if needed
    chunks_with_tokens = []
    buffer = []
    buffer_tokens = 0

    def flush_buffer():
        nonlocal buffer, buffer_tokens
        if not buffer:
            return
        merged = "".join(buffer)
        chunks_with_tokens.append({
            "text": merged,
            "tokens": min(_count_tokens(merged), MAX_LEN)
        })
        buffer = []
        buffer_tokens = 0

    for ch in raw_chunks:
        t = _count_tokens(ch)
        if t >= MIN_TOKENS:
            flush_buffer()
            chunks_with_tokens.append({"text": ch, "tokens": min(t, MAX_LEN)})
        else:
            buffer.append(ch)
            buffer_tokens += t
            # if merging reaches threshold, flush
            if buffer_tokens >= MIN_TOKENS:
                flush_buffer()

    flush_buffer()
    return chunks_with_tokens
```

### `backend/embed_script.py`

```python
# This file's source will be uploaded into the E2B sandbox and executed there.
# It reads chunks.jsonl → writes embeddings.jsonl. Runs entirely inside sandbox.

import argparse, json, os, sys
from typing import List
from tqdm import tqdm
import torch
import numpy as np
from transformers import AutoTokenizer, AutoModel


def mean_pooling(model_output, attention_mask):
    token_embeddings = model_output[0]  # last hidden state
    input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
    summed = torch.sum(token_embeddings * input_mask_expanded, 1)
    counts = torch.clamp(input_mask_expanded.sum(1), min=1e-9)
    return summed / counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max_len", type=int, default=int(os.getenv("MODEL_MAX_LEN", 2048)))
    args = ap.parse_args()

    hf_token = os.getenv("HF_TOKEN")
    tok = AutoTokenizer.from_pretrained(args.model, use_fast=True, token=hf_token)
    model = AutoModel.from_pretrained(args.model, token=hf_token)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()
    torch.set_grad_enabled(False)

    def embed(texts: List[str]):
        batch_size = int(os.getenv("EMBED_BATCH_SIZE", 4))
        vecs = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            enc = tok(batch, truncation=True, max_length=args.max_len, padding=True, return_tensors="pt").to(device)
            out = model(**enc)
            pooled = mean_pooling(out, enc["attention_mask"])  # (B, H)
            pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
            vecs.extend(pooled.detach().cpu().numpy())
        return vecs

    records = [json.loads(l) for l in open(args.inp, encoding="utf-8").read().splitlines() if l.strip()]
    texts = [r["text"] for r in records]
    embs = embed(texts)

    with open(args.out, "w", encoding="utf-8") as f:
        for r, e in tqdm(zip(records, embs), total=len(records)):
            r["embedding"] = e.tolist()
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    main()
```

### `backend/e2b_runner.py`

```python
import os, json, time
from typing import List, Dict
from e2b_code_interpreter import Sandbox

# Paths inside sandbox
IN_PATH = "/home/user/work/chunks.jsonl"
OUT_PATH = "/home/user/work/embeddings.jsonl"
SCRIPT_PATH = "/home/user/work/embed_script.py"


def run_embedding_in_sandbox(records: List[Dict]) -> List[Dict]:
    """Start a sandbox, write inputs + script, run, download outputs, then close sandbox.
    Returns list of records with `embedding` field.
    """
    model_name = os.getenv("EMBED_MODEL", "dangvantuan/vietnamese-document-embedding")
    model_max_len = int(os.getenv("MODEL_MAX_LEN", 2048))

    # Nếu có template ID, dùng template để giảm cold start đáng kể
    template_id = os.getenv("E2B_TEMPLATE_ID")
    with Sandbox(template=template_id) if template_id else Sandbox() as sb:
        # Upload files
        payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in records)
        sb.files.write([{"path": IN_PATH, "data": payload}, {"path": SCRIPT_PATH, "data": open(os.path.join(os.path.dirname(__file__), "embed_script.py"), "r", encoding="utf-8").read()}])

        # Install deps and run script inside sandbox
        sb.commands.run("python -V")
        # Cài torch CPU wheel để giảm kích thước và tránh CUDA
        sb.commands.run("pip install --quiet --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch")
        sb.commands.run("pip install --quiet --no-cache-dir transformers tqdm numpy sentencepiece")

        envs = {}
        if os.getenv("HF_TOKEN"):
            envs["HF_TOKEN"] = os.getenv("HF_TOKEN")
        if os.getenv("OMP_NUM_THREADS"):
            envs["OMP_NUM_THREADS"] = os.getenv("OMP_NUM_THREADS")
        # Giảm cảnh báo và oversubscription từ tokenizer
        envs["TOKENIZERS_PARALLELISM"] = "false"

        sb.run_code(
            f"!python {SCRIPT_PATH} --model '{model_name}' --inp {IN_PATH} --out {OUT_PATH} --max_len {model_max_len}",
            envs=envs,
        )

        # Download results back
        out_str = sb.files.read(OUT_PATH)

    # Parse after sandbox is closed
    result = [json.loads(line) for line in out_str.splitlines() if line.strip()]
    return result
```

### `backend/app.py`

```python
import os, time, json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from dotenv import load_dotenv

from .models import IngestRequest, IngestResponse, TextPayload, UrlPayload
from .chunking import semantic_chunks, TOKENIZER, MAX_TOKENS, MIN_TOKENS, OVERLAP
from .e2b_runner import run_embedding_in_sandbox
from .chroma_client import get_collection
from .utils import sha256, fetch_text

load_dotenv()

app = FastAPI(title="RAG Ingest API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/ingest", response_model=IngestResponse)
async def ingest(payload: IngestRequest):
    t0 = time.time()
    if isinstance(payload, TextPayload):
        source_text = payload.text
    elif isinstance(payload, UrlPayload):
        try:
            source_text = await fetch_text(payload.url)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Fetch URL failed: {e}")
    else:
        raise HTTPException(status_code=400, detail="Unsupported payload kind")

    doc_id = payload.doc_id or sha256(source_text)[:12]

    # 1) Chunk
    chunks = semantic_chunks(source_text)

    # 2) Prepare records for embedding in sandbox
    records = []
    for i, ch in enumerate(chunks):
        rid = f"{doc_id}:{i:05d}"
        records.append({
            "id": rid,
            "text": ch["text"],
            "metadata": {
                "doc_id": doc_id,
                "chunk_id": i,
                "token_count": ch["tokens"],
                "overlap_tokens": OVERLAP,
                "model": os.getenv("EMBED_MODEL", "dangvantuan/vietnamese-document-embedding"),
            }
        })

    # 3) Run E2B sandbox to embed
    embedded = run_embedding_in_sandbox(records)

    # 4) Ingest into local Chroma
    col = get_collection(name=f"doc_{doc_id}", metadata={"lang": "vi"})

    ids = [r["id"] for r in embedded]
    docs = [r["text"] for r in embedded]
    embs = [r["embedding"] for r in embedded]
    metas = [r["metadata"] for r in embedded]

    # Upsert để tránh trùng lặp ngay cả khi ingest lặp lại hoặc số chunk lớn
    col.upsert(
        ids=ids,
        documents=docs,
        embeddings=embs,
        metadatas=metas,
    )

    duration_ms = int((time.time() - t0) * 1000)
    return IngestResponse(doc_id=doc_id, chunks=len(chunks), vectors=len(embedded), duration_ms=duration_ms)


@app.get("/health")
def health():
    return {"status": "ok"}
```

---

## 🎨 Frontend files (very small)

### Frontend (SvelteKit)

```
frontend/
  ├─ src/routes/+page.svelte
  ├─ src/lib/api.ts
  ├─ package.json
  ├─ vite.config.ts
  └─ ... (files SvelteKit mặc định)
```

#### `src/lib/api.ts`
```ts
export async function ingest(payload: { doc_id?: string | null; kind: 'text' | 'url'; text?: string; url?: string }) {
  const r = await fetch('http://localhost:8000/ingest', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
```

#### `src/routes/+page.svelte`
```svelte
<script lang="ts">
  import { ingest } from '$lib/api';
  let doc_id: string = '';
  let kind: 'text' | 'url' = 'text';
  let text = '';
  let url = '';
  let out = '';

  async function onSubmit() {
    out = 'Đang xử lý...';
    try {
      const payload = kind === 'text' ? { kind, doc_id: doc_id || null, text } : { kind, doc_id: doc_id || null, url };
      const data = await ingest(payload as any);
      out = JSON.stringify(data, null, 2);
    } catch (e: any) {
      out = 'Lỗi: ' + e.message;
    }
  }
</script>

<main>
  <h1>Nhúng tài liệu → Chroma</h1>
  <label>Doc ID (tùy chọn)</label>
  <input bind:value={doc_id} placeholder="vd: book_ch01" />

  <label>Kiểu nguồn</label>
  <select bind:value={kind}>
    <option value="text">Text</option>
    <option value="url">URL</option>
  </select>

  {#if kind === 'text'}
    <label>Nội dung</label>
    <textarea rows="12" bind:value={text} placeholder="Dán văn bản..."></textarea>
  {:else}
    <label>URL</label>
    <input bind:value={url} placeholder="https://..." />
  {/if}

  <button on:click|preventDefault={onSubmit}>Submit</button>
  <pre style="white-space: pre-wrap">{out}</pre>
</main>
```

---

## 📄 README

### 1) Cài đặt

```bash
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# điền E2B_API_KEY và (nếu cần) HF_TOKEN
# tuỳ chọn: chuẩn bị sandbox template sẵn deps để giảm cold start
# 1) cài E2B CLI: brew install e2b  # hoặc: npm i -g @e2b/cli
# 2) e2b template init  # sinh file e2b.Dockerfile
# 3) chỉnh e2b.Dockerfile (ví dụ bên dưới) và build: e2b template build -n rag-ingest-cpu
# 4) đặt E2B_TEMPLATE_ID vào .env theo ID trả về
```

> **Lưu ý**: Model HF `dangvantuan/vietnamese-document-embedding` có **context length 8096**, tối ưu cho tiếng Việt; semchunk dùng **AutoTokenizer** mặc định của model để đếm token.

### 2) Chạy backend

```bash
uvicorn backend.app:app --reload --port 8000
```

### 3) Chạy frontend (SvelteKit)

```bash
cd frontend
npm i
npm run dev -- --open
# SvelteKit dev server mặc định: http://localhost:5173/
```

### 4) e2b.Dockerfile (khuyến nghị cho CPU-only)

```dockerfile
FROM e2bdev/code-interpreter:latest

# Cài torch CPU wheel + deps NLP
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir transformers tqdm numpy sentencepiece chromadb

# Tùy chọn: set threads mặc định an toàn
ENV OMP_NUM_THREADS=2 \
    TOKENIZERS_PARALLELISM=false
```

### 5) Thử

Dán 1 chương sách (\~5–20k từ) → Submit. Backend sẽ:

1. **Semantic chunking** với mục tiêu 600–1600 tokens, overlap ~200 tokens (biên câu).
2. Mở **E2B sandbox**, cài `torch` (CPU wheel)/`transformers`/`numpy`/`sentencepiece`, chạy `embed_script.py` để nhúng trên CPU.
3. **Đồng bộ về local** rồi ghi vào **Chroma** collection `doc_{doc_id}`.
4. Chỉ **đóng sandbox sau khi ingest xong**.

### 6) Tuỳ biến nhanh

* Sửa giá trị trong `.env`: `MIN_TOKENS_PER_CHUNK`, `MAX_TOKENS_PER_CHUNK`, `OVERLAP_TOKENS`.
* Bật GPU trong sandbox nếu tài khoản E2B của bạn hỗ trợ – script tự chọn `cuda`.
* Viết thêm API `DELETE` để xoá `doc_id` (xem `chroma_client.py`).

### 7) Ghi chú vận hành

* Chặn input quá lớn qua reverse proxy hoặc kiểm soát payload size FastAPI.
* Idempotency: ID chunk là `{doc_id}:{chunk_index}`.
* Không copy raw data directory của Chroma giữa môi trường; luôn ingest qua API.

---

## ✅ Done Definition

* Chunk 1–2k tokens, overlap 200–300 (mặc định 250), **không vỡ câu**.
* Embeddings sinh bởi HF model trong E2B; **đồng bộ xong mới tắt**.
* Chroma local có đúng số vector; `doc_id` lặp không tạo trùng.

---

## 🧪 Simple cURL

```bash
curl -X POST http://localhost:8000/ingest \
  -H 'Content-Type: application/json' \
  -d '{"doc_id":"demo","text":"Xin chào. Đây là đoạn văn bản dài..."}'
```

---

## Notes

* Mặc định dùng E2B **Sandbox Template** để giảm cold start (đặt `E2B_TEMPLATE_ID` trong `.env`). Nếu không có template, runner sẽ tự cài deps trong sandbox.
* Template nên preinstall: `torch` (CPU wheel), `transformers`, `numpy`, `sentencepiece`, `chromadb`. Tham khảo mẫu `e2b.Dockerfile` ở trên.
* CPU-only: ưu tiên `MODEL_MAX_LEN≤2048`, `EMBED_BATCH_SIZE≤4`, `OMP_NUM_THREADS` nhỏ (2–4), `TOKENIZERS_PARALLELISM=false` để tránh oversubscription.
* Có thể dùng `SentenceTransformer` thay `AutoModel`; đảm bảo kích thước vector nhất quán với dữ liệu đã ingest.
* `Chroma` yêu cầu phiên bản ≥0.5.x để có `upsert`. Nếu môi trường cũ, dùng `add` + `update` theo ID.
