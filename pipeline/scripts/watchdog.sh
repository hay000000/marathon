#!/usr/bin/env bash
# 수집이 살아 있는지 한 번 확인합니다. 문제가 있으면 출력하고 1로 끝납니다.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PIPELINE_DIR/dags"
exec python -m marathon_pipeline.watchdog
