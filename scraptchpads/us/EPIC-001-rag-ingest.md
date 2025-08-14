## EPIC-001: RAG Ingest MVP (CPU-only, E2B Sandbox Template + Chroma + SvelteKit)

### Mục tiêu
- Xây dựng pipeline ingest end-to-end: Frontend (SvelteKit) → Backend FastAPI → E2B sandbox embed → đồng bộ local Chroma.
- Tối ưu CPU-only (không GPU), dùng E2B Sandbox Template để giảm cold start.

### Phạm vi
- Ingest văn bản tiếng Việt từ text hoặc URL; chunking semchunk 600–1600 tokens, overlap ~200; embed HF; lưu Chroma local.
- Không bao gồm truy vấn RAG/QA (chỉ ingest).

### User Stories liên quan
- US-001: Backend Ingest API (Union payload)
- US-002: Chunking bằng semchunk
- US-003: Embedding trong E2B Sandbox (Template)
- US-004: Lưu trữ và quản lý dữ liệu Chroma
- US-005: Frontend SvelteKit
- US-006: Cấu hình & Secrets & Môi trường
- US-007: Quan sát (Observability) & Bảo mật

### Tiến độ tổng quan
- [ ] US-001 (5/7)
- [ ] US-002 (3/4)
- [ ] US-003 (5/6)
- [ ] US-004 (3/4)
- [ ] US-005 (0/4)
- [ ] US-006 (1/3)
- [ ] US-007 (0/4)

### Tiêu chí hoàn thành EPIC
- Ingest được text/URL → trả JSON với `doc_id/chunks/vectors/duration_ms`.
- Chroma local có đủ vectors, không trùng khi ingest lặp.
- Sandbox chạy CPU-only ổn định (không cài CUDA), cold start thấp nhờ Template (đã prefetch model trong e2b.Dockerfile).

