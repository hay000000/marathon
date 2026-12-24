#!/usr/bin/env bash
# 한 번만 실행: conda 환경 두 개(Airflow, dbt), DB 두 개, marathon 스키마, Airflow 메타데이터를 준비합니다.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

if [ ! -x "$CONDA_BASE/envs/$CONDA_ENV/bin/airflow" ]; then
  "$CONDA_BASE/bin/conda" create -y -n "$CONDA_ENV" python=3.11
  pip install "apache-airflow[postgres]==3.3.2" \
    --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.3.2/constraints-3.11.txt
  pip install -r "$PIPELINE_DIR/requirements.txt"
fi

# dbt: Airflow와 라이브러리가 겹치지 않게 conda 환경을 따로 둡니다
if [ ! -x "$DBT_BIN" ]; then
  "$CONDA_BASE/bin/conda" create -y -n "$DBT_ENV" python=3.11
  "$CONDA_BASE/envs/$DBT_ENV/bin/pip" install "dbt-core~=1.12" "dbt-postgres~=1.11"
fi

# Airflow 자체 기록용 DB (WSL PostgreSQL)
if ! psql -w -d postgres -Atc "select 1 from pg_database where datname='$AIRFLOW_META_DB'" | grep -q 1; then
  psql -w -d postgres -c "create database \"$AIRFLOW_META_DB\""
fi

# 수집 결과용 marathon 스키마 (Windows PostgreSQL)
psql -w -h "$MARATHON_PGHOST" -p "$MARATHON_PGPORT" -U "$MARATHON_PGUSER" -d "$MARATHON_DB" \
  -v ON_ERROR_STOP=1 -f "$PIPELINE_DIR/sql/schema.sql"
mkdir -p "$AIRFLOW_HOME"
airflow db migrate
echo "준비 끝. 실행: bash $PIPELINE_DIR/scripts/start.sh"
