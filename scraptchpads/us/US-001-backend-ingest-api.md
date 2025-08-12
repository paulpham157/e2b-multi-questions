## US-001: Backend Ingest API (FastAPI, Union payload)

### Mục tiêu
- Cung cấp POST `POST /ingest` nhận `IngestRequest` dạng union: `TextPayload | UrlPayload` (discriminated bằng `kind`).
- Trả về `IngestResponse { doc_id, chunks, vectors, duration_ms }`.

### Acceptance Criteria
- Gửi body `{"kind":"text","text":"..."}` hoặc `{"kind":"url","url":"..."}` đều ingest thành công.
- Lỗi fetch URL trả `400` với thông điệp rõ ràng.
- CORS hoạt động cho frontend dev.

### Tasks
- [ ] Khai báo models Pydantic v2: `TextPayload`, `UrlPayload`, `IngestRequest` (union) trong `backend/models.py`.
- [ ] Thêm `fetch_text(url)` dùng `httpx` (timeout, redirect) trong `backend/utils.py`.
- [ ] Route `POST /ingest` (async): phân nhánh theo `kind`, đọc env, orchestrate chunk → embed → upsert Chroma.
- [ ] Route `GET /health` trả `{status:"ok"}`.
- [ ] CORS middleware cho dev (`allow_origins=["*"]`).
- [ ] Giới hạn kích thước payload (FastAPI/ASGI config hoặc reverse proxy ghi chú).
- [ ] Tài liệu JSON payload mẫu và response trong README.

### Theo dõi tiến độ
- Tổng: 7 nhiệm vụ — Hoàn thành: 0/7

