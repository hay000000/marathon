#!/usr/bin/env bash
# 한 번만: conda 환경 marathon_api 만들기
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
if [ ! -x "$CONDA_BASE/envs/$API_ENV/bin/python" ]; then
  "$CONDA_BASE/bin/conda" create -y -n "$API_ENV" python=3.12
fi
"$CONDA_BASE/envs/$API_ENV/bin/pip" install -r "$API_DIR/requirements.txt"
