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
    length = enc["length"][0] if isinstance(enc["length"], list) else enc["length"]
    return int(length)


def semantic_chunks(text: str) -> List[Dict]:
    """Split `text` to chunks targeting [MIN_TOKENS, MAX_TOKENS] with absolute overlap in tokens.
    semchunk enforces an upper bound; we nudge sizes upward by merging tails under MIN_TOKENS.
    """
    raw_chunks = CHUNKER(text, overlap=OVERLAP)

    chunks_with_tokens = []
    buffer: List[str] = []
    buffer_tokens = 0

    def flush_buffer():
        nonlocal buffer, buffer_tokens
        if not buffer:
            return
        merged = "".join(buffer)
        chunks_with_tokens.append({"text": merged, "tokens": min(_count_tokens(merged), MAX_LEN)})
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
            if buffer_tokens >= MIN_TOKENS:
                flush_buffer()

    flush_buffer()
    return chunks_with_tokens
