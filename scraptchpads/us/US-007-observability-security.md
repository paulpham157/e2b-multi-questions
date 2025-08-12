## US-007: Quan sát (Observability) & Bảo mật

### Mục tiêu
- Theo dõi thời gian ingest (`duration_ms`), log lỗi rõ ràng, hạn chế rủi ro bảo mật cơ bản.

### Acceptance Criteria
- Lỗi fetch URL trả thông điệp chi tiết, nhưng không rò rỉ secrets.
- Hạn chế CORS ở production (không `*`).
- Giới hạn kích thước request payload.

### Tasks
- [ ] Log theo bước: chunk count, batch size embed, thời gian sandbox.
- [ ] Xử lý lỗi `httpx`/Transformers/PyTorch với HTTPException phù hợp.
- [ ] Cấu hình CORS dành cho production (env-controlled).
- [ ] Ghi chú reverse proxy limit body size.

### Theo dõi tiến độ
- Tổng: 4 nhiệm vụ — Hoàn thành: 0/4

