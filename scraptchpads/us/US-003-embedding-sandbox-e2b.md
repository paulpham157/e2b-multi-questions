## US-003: Embedding trong E2B Sandbox (Template, CPU-only)

### Mục tiêu
- Nhúng văn bản bằng HF model trong E2B sandbox, ưu tiên dùng Sandbox Template để giảm cold start.

### Acceptance Criteria
- Với `E2B_TEMPLATE_ID` hợp lệ, sandbox khởi tạo nhanh, không cài đặt lại nặng (torch/transformers...).
- Không yêu cầu GPU, chạy mượt trên CPU (batch nhỏ, context ≤ 2048).

### Tasks
- [ ] Chuẩn bị `e2b.Dockerfile` (torch CPU wheel, transformers, numpy, sentencepiece, chromadb; ENV threads).
- [ ] Build template bằng E2B CLI; lưu `E2B_TEMPLATE_ID` vào `.env`.
- [ ] `e2b_runner.py`: mở sandbox với `template=E2B_TEMPLATE_ID` (fallback `Sandbox()` nếu thiếu).
- [ ] Upload `chunks.jsonl` + `embed_script.py`; chạy script; tải về `embeddings.jsonl`.
- [ ] `embed_script.py`: mean pooling + L2 normalize, batch từ env `EMBED_BATCH_SIZE`, `MODEL_MAX_LEN` từ env.
- [ ] Thiết lập env trong sandbox: `HF_TOKEN` (nếu có), `OMP_NUM_THREADS`, `TOKENIZERS_PARALLELISM=false`.

### Theo dõi tiến độ
- Tổng: 6 nhiệm vụ — Hoàn thành: 0/6

