## US-006: Cấu hình, Secrets, Môi trường vận hành

### Mục tiêu
- Quản lý `.env` và biến môi trường cho CPU-only, E2B và Chroma; tài liệu hoá rõ ràng.

### Acceptance Criteria
- `.env.example` đầy đủ: `E2B_API_KEY`, `HF_TOKEN`, `CHROMA_DIR`, `EMBED_MODEL`, `MIN/MAX/OVERLAP/MODEL_MAX_LEN`, `EMBED_BATCH_SIZE`, `OMP_NUM_THREADS`, `E2B_TEMPLATE_ID`.
- Hướng dẫn tạo Template E2B và set `E2B_TEMPLATE_ID`.

### Tasks
- [x] Rà soát và cập nhật `.env.example`.
- [ ] README hướng dẫn thiết lập env + E2B CLI (init/build template) + cấu hình đường dẫn tuyệt đối cho `CHROMA_DIR` khi deploy.
- [ ] Ghi chú hạn chế tải payload lớn và cấu hình CORS.

### Theo dõi tiến độ
- Tổng: 3 nhiệm vụ — Hoàn thành: 1/3

