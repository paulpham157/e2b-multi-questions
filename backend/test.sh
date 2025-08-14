#!/bin/bash

curl -X POST http://localhost:8000/ingest \
      -H 'Content-Type: application/json' \
      -d '{"kind":"text","doc_id":"demo","text":"Xin chào ..."}'

# Hoặc
# curl -X POST http://localhost:8000/ingest \
#       -H 'Content-Type: application/json' \
#       -d '{"kind":"url","url":"https://example.com"}'

# Rồi kiểm tra dữ liệu local:
# Xác nhận collection doc_{doc_id} đã có vectors trong CHROMA_DIR chưa