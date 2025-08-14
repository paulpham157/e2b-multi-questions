#!/bin/bash
set -euo pipefail

uvicorn app:app --reload --port 8000