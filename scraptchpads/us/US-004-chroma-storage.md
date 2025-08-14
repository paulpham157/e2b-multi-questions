## US-004: Lưu trữ Chroma (Persistent, Upsert, Idempotent)

### Mục tiêu
- Lưu vectors/documents/metadata vào Chroma local bằng `PersistentClient`, idempotent bằng `upsert`.

### Acceptance Criteria
- Collection `doc_{doc_id}` chứa đúng số lượng vectors, không trùng khi ingest lặp.
- Dữ liệu tồn tại trên đĩa tại `CHROMA_DIR` (đường dẫn rõ ràng/absolute khi deploy).

### Tasks
- [x] Khởi tạo `PersistentClient` với `CHROMA_DIR` (tạo thư mục nếu chưa có).
- [x] `get_or_create_collection(name, metadata)`.
- [x] Upsert toàn bộ batch `{ids, documents, embeddings, metadatas}`.
- [ ] (Tuỳ chọn) API `DELETE` theo `doc_id` để dọn dữ liệu.

### Theo dõi tiến độ
- Tổng: 4 nhiệm vụ — Hoàn thành: 3/4

