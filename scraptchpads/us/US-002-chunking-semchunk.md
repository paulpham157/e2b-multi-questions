## US-002: Chunking bằng semchunk (CPU defaults)

### Mục tiêu
- Tách văn bản theo semchunk với tokenizer của model HF, mục tiêu 600–1600 tokens, overlap 200, gộp đuôi ngắn.

### Acceptance Criteria
- Chunk không vỡ câu (tuân thủ logic semchunk), kích thước trung bình trong khoảng mục tiêu.
- Đuôi < MIN được gộp vào chunk trước/sau hợp lý.

### Tasks
- [x] Cấu hình `AutoTokenizer` theo `EMBED_MODEL`.
- [x] Cấu hình env: `MIN_TOKENS_PER_CHUNK`, `MAX_TOKENS_PER_CHUNK`, `OVERLAP_TOKENS`, `MODEL_MAX_LEN` (CPU-friendly).
- [x] Hàm `semantic_chunks(text)` trả danh sách `{text, tokens}`.
- [ ] Kiểm thử thủ công với đoạn text lớn (manual run) và log phân phối tokens.

### Theo dõi tiến độ
- Tổng: 4 nhiệm vụ — Hoàn thành: 3/4

