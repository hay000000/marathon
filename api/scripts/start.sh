#!/usr/bin/env bash
# API 띄우기 → http://localhost:8000/docs (Swagger)
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$API_DIR"
exec fastapi dev app/main.py --host 0.0.0.0 --port "${API_PORT:-8000}"
