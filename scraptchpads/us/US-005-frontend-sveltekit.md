## US-005: Frontend SvelteKit (Form ingest text/URL)

### Mục tiêu
- SvelteKit page cho phép nhập `doc_id` (tùy chọn), chọn `kind: text|url`, dán text hoặc URL, gọi `POST /ingest`, hiển thị JSON.

### Acceptance Criteria
- UI đơn giản, submit không reload trang, hiển thị lỗi HTTP rõ ràng.
- Cấu hình dev server hoạt động với CORS backend.

### Tasks
- [ ] Tạo project SvelteKit, thêm `src/lib/api.ts` và `src/routes/+page.svelte` theo skeleton.
- [ ] Gọi API bằng `fetch` (node/browser) với JSON payload union; parse và hiện kết quả.
- [ ] Thêm lint + formatter cơ bản (tuỳ chọn).
- [ ] README hướng dẫn chạy `npm run dev`.

### Theo dõi tiến độ
- Tổng: 4 nhiệm vụ — Hoàn thành: 0/4

