#!/usr/bin/env bash
# Airflow를 띄웁니다 (api-server, scheduler, dag-processor, triggerer 한 번에).
# 로그인 비밀번호: $AIRFLOW_HOME/simple_auth_manager_passwords.json.generated
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
echo "Airflow 화면: http://localhost:$AIRFLOW__API__PORT"
exec airflow standalone
