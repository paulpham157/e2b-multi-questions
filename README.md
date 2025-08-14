# RAG Ingest (CPU-only) – Tổng quan dự án

Dự án cung cấp chuỗi nạp dữ liệu đầu–cuối: Frontend (SvelteKit) → Backend FastAPI → E2B Sandbox Template để nhúng (embed) văn bản tiếng Việt bằng Hugging Face → lưu embeddings vào Chroma (cục bộ).

## Tiến độ hiện tại
- Backend API (union text/url), tách đoạn (chunking), Chroma upsert, E2B runner (Template + timeout), tệp `.env` mẫu: gần xong
- Frontend SvelteKit: đang khởi tạo (chưa có mã hoàn chỉnh)
- Tài liệu/triển khai: cần bổ sung hướng dẫn biến môi trường và triển khai

## Cấu hình khuyến nghị (E2B CPU-only)
- Khuyến nghị: 4 vCPU, 8 GB RAM, Template đã cài sẵn phụ thuộc và tải sẵn mô hình
- Biến runtime: `MODEL_MAX_LEN=2048`, `EMBED_BATCH_SIZE=4`, `OMP_NUM_THREADS=2`
- Gói E2B phù hợp: Pro (dùng Template + cấu hình CPU/RAM linh hoạt)

Ước lượng chi phí (ví dụ 1 lần ingest ~ 5 phút = 300 giây, 4 vCPU + 8 GiB):
- CPU: 4 × 0,000014 USD/s × 300 ≈ 0,0168 USD
- RAM: 8 × 0,0000045 USD/GiB/s × 300 ≈ 0,0108 USD
- Tổng ~ 0,0276 USD/lần ingest (chưa gồm phí cố định gói nếu có). Với 1000 lần/tháng ~ 27,6 USD + phí gói cố định (nếu áp dụng).

Lưu ý: Lần đầu có thể chậm do cụm máy chủ tải ảnh template; sau đó sandbox khởi tạo rất nhanh.

## Hướng dẫn phát triển
1) Python env + deps
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
```

2) Tạo `.env`
```bash
cp backend/.env.example backend/.env
# Điền: E2B_API_KEY, CHROMA_DIR (nên là đường dẫn tuyệt đối), tùy chọn HF_TOKEN, E2B_TEMPLATE_ID, E2B_TIMEOUT_MS
```

3) Dựng Sandbox Template (rất nên dùng)
```bash
cd backend
e2b template build -n rag-ingest-cpu
# Dùng Template ID hiển thị và đặt vào backend/.env → E2B_TEMPLATE_ID=...
```

4) Chạy backend
```bash
sh backend/run.sh
# hoặc: uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

5) Thử nạp dữ liệu
```bash
curl -X POST http://localhost:8000/ingest \
  -H 'Content-Type: application/json' \
  -d '{"kind":"text","doc_id":"demo","text":"Xin chào ..."}'

curl -X POST http://localhost:8000/ingest \
  -H 'Content-Type: application/json' \
  -d '{"kind":"url","url":"https://example.com"}'
```

## Hướng dẫn triển khai (sản xuất)
- Backend:
  - Chạy bằng `gunicorn -k uvicorn.workers.UvicornWorker backend.app:app -b 0.0.0.0:8000 -w 2`
  - Đặt reverse proxy (Nginx/Caddy), cấu hình giới hạn payload (vd: `client_max_body_size 10m;`)
  - Dùng biến môi trường: `E2B_API_KEY`, `E2B_TEMPLATE_ID`, `CHROMA_DIR` (absolute, mount volume), `MODEL_MAX_LEN`, `EMBED_BATCH_SIZE`, `OMP_NUM_THREADS`, `E2B_TIMEOUT_MS`
  - Production CORS: thu hẹp `allow_origins`
- E2B:
  - Dùng Template đã dựng (đã cài sẵn phụ thuộc + tải sẵn mô hình) để giảm thời gian khởi động
  - Chạy CPU-only, không cần GPU
- Frontend (SvelteKit):
  - `npm run build` và deploy theo adapter (Node/Static), trỏ API về backend URL

---

# Giới thiệu về E2B.dev

[E2B.dev](https://e2b.dev) là nền tảng hạ tầng (infra) hiện đại cho phép tạo và quản lý môi trường sandbox tính toán động, hỗ trợ cả môi trường dòng lệnh lẫn giao diện desktop đồ họa. E2B giúp các nhà phát triển dễ dàng tích hợp, mở rộng và vận hành các agent AI, code interpreter, hoặc các workflow tự động hóa phức tạp với khả năng scale linh hoạt.

## Ứng dụng tiêu biểu

- **Tạo câu hỏi đa dạng tự động, quy mô lớn**: Sử dụng E2B để sinh hàng loạt câu hỏi, đề thi, hoặc nội dung kiểm tra cho giáo dục, luyện thi, hoặc các hệ thống adaptive learning.
- **Education, đa dạng hóa nội dung, mô phỏng**: Tạo môi trường học tập, mô phỏng tình huống, hoặc xây dựng các bài tập tương tác, realtime game với khả năng tạo mới cảnh vật và cốt truyện liên tục.
- **Open Lovable, Firecrawl + LLM API + code interpreter env**: Kết hợp các API LLM, crawling, và môi trường thực thi code để xây dựng các agent AI mạnh mẽ, tự động hóa quy trình hoặc phân tích dữ liệu nâng cao.
- **Compute Use, Sandbox with desktop graphical environment**: Chạy các tác vụ nặng, thử nghiệm phần mềm, hoặc phát triển AI agent trong môi trường desktop ảo an toàn, cô lập.

## Tính năng nổi bật

- **Sandbox động, cấu hình linh hoạt**: Tạo môi trường ảo hóa (sandbox) với cấu hình CPU, RAM, lưu trữ tùy ý, hỗ trợ cả môi trường dòng lệnh và desktop GUI.
- **Tích hợp dễ dàng với LLM, API, code interpreter**: Hỗ trợ các workflow AI phức tạp, multi-agent, hoặc các tác vụ cần thực thi code an toàn.
- **Khả năng mở rộng lớn**: Dễ dàng khởi tạo và quản lý hàng trăm ngàn sandbox đồng thời, phù hợp cho cả nghiên cứu AI lẫn sản phẩm thương mại.

## Thông số gói Pro của E2B.dev

- **CPU**: Lên đến 8 vCPU (0,000014 USD/giây cho 1 vCPU, 0,000112 USD/giây cho 8 vCPU)
- **RAM**: Lên đến 8.192 MiB (8 GiB), 0,0000045 USD/GiB/giây
- **Lưu trữ**: Lên đến 20 GiB (miễn phí)
- **Thời lượng phiên sandbox**: Tối đa 24 giờ
- **Số lượng sandbox đồng thời**: Tối đa 100
- **Tùy chỉnh CPU/RAM**: Giá cố định 150 USD/tháng + chi phí sử dụng

## Case study nổi bật (28/07/2025)

- **Perplexity**: Triển khai phân tích dữ liệu nâng cao cho người dùng Pro chỉ trong 1 tuần.
- **Manus**: Vận hành máy ảo đa tác vụ tự trị (multi-agent systems) với E2B.
- **Groq**: Thực thi mã an toàn, hiệu quả trong hệ thống Compound AI.
- **Hugging Face & LMArena (UC Berkeley)**: Mở rộng quy mô nghiên cứu AI, triển khai hàng trăm ngàn sandbox nhanh chóng.

> 88% các công ty Fortune 100 đã đăng ký và sử dụng nền tảng E2B.

## Tài nguyên tham khảo

- [E2B Github](https://github.com/e2b-dev)
- [Awesome AI Agents](https://github.com/e2b-dev/awesome-ai-agents)

---

## This repository is sponsored by E2B

[![SPONSORED BY E2B FOR STARTUPS](https://img.shields.io/badge/SPONSORED%20BY-E2B%20FOR%20STARTUPS-ff8800?style=for-the-badge)](https://e2b.dev/startups)
