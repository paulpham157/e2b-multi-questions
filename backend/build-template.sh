#!/bin/bash

rm e2b.toml
e2b template init
e2b template build -n rag-ingest-cpu
# Rồi lấy ID để set E2B_TEMPLATE_ID