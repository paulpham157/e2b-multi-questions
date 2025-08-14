# This script runs inside the E2B sandbox. It reads chunks.jsonl → writes embeddings.jsonl.

import argparse, json, os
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
            batch = texts[i : i + batch_size]
            enc = tok(
                batch, truncation=True, max_length=args.max_len, padding=True, return_tensors="pt"
            ).to(device)
            out = model(**enc)
            pooled = mean_pooling(out, enc["attention_mask"])  # (B, H)
            pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
            vecs.extend(pooled.detach().cpu().numpy())
        return vecs

    records = [
        json.loads(l) for l in open(args.inp, encoding="utf-8").read().splitlines() if l.strip()
    ]
    texts = [r["text"] for r in records]
    embs = embed(texts)

    with open(args.out, "w", encoding="utf-8") as f:
        for r, e in tqdm(zip(records, embs), total=len(records)):
            r["embedding"] = e.tolist()
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
