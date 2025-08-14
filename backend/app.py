import os, time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Hỗ trợ chạy như package (backend.app) hoặc độc lập trong thư mục backend
try:
    from .models import IngestRequest, IngestResponse, TextPayload, UrlPayload
    from .chunking import semantic_chunks, OVERLAP
    from .e2b_runner import run_embedding_in_sandbox
    from .chroma_client import get_collection
    from .utils import sha256, fetch_text
except ImportError:  # chạy độc lập trong thư mục backend
    from models import IngestRequest, IngestResponse, TextPayload, UrlPayload
    from chunking import semantic_chunks, OVERLAP
    from e2b_runner import run_embedding_in_sandbox
    from chroma_client import get_collection
    from utils import sha256, fetch_text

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
    model_name = os.getenv("EMBED_MODEL", "dangvantuan/vietnamese-document-embedding")
    for i, ch in enumerate(chunks):
        rid = f"{doc_id}:{i:05d}"
        records.append(
            {
                "id": rid,
                "text": ch["text"],
                "metadata": {
                    "doc_id": doc_id,
                    "chunk_id": i,
                    "token_count": ch["tokens"],
                    "overlap_tokens": OVERLAP,
                    "model": model_name,
                },
            }
        )

    # 3) Run E2B sandbox to embed
    embedded = run_embedding_in_sandbox(records)

    # 4) Ingest into local Chroma
    col = get_collection(name=f"doc_{doc_id}", metadata={"lang": "vi"})
    ids = [r["id"] for r in embedded]
    docs = [r["text"] for r in embedded]
    embs = [r["embedding"] for r in embedded]
    metas = [r["metadata"] for r in embedded]
    col.upsert(ids=ids, documents=docs, embeddings=embs, metadatas=metas)

    duration_ms = int((time.time() - t0) * 1000)
    return IngestResponse(
        doc_id=doc_id, chunks=len(chunks), vectors=len(embedded), duration_ms=duration_ms
    )


@app.get("/health")
def health():
    return {"status": "ok"}
