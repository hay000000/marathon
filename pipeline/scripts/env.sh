# WSL에서 `source pipeline/scripts/env.sh` 로 불러 씁니다.
# 값을 바꾸려면 이 파일을 불러오기 전에 export 하세요.
PIPELINE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

export CONDA_ENV="${CONDA_ENV:-marathon_airflow}"
export CONDA_BASE="${CONDA_BASE:-$HOME/miniconda3}"
export PATH="$CONDA_BASE/envs/$CONDA_ENV/bin:$PATH"

# Airflow 자체 기록: WSL 안의 PostgreSQL (localhost:5432)
export PGHOST="${PGHOST:-localhost}" PGPORT="${PGPORT:-5432}" PGUSER="${PGUSER:-postgres}"
export AIRFLOW_META_DB="${AIRFLOW_META_DB:-marathon_airflow}"

# 수집 결과: Windows의 PostgreSQL (DBeaver의 localhost:15432) → postgres DB의 marathon 스키마
# WSL에서 Windows는 기본 게이트웨이 주소로 보입니다 (재부팅하면 바뀌므로 매번 계산).
# 비밀번호는 ~/.pgpass 에서 읽습니다:  *:15432:*:postgres:비밀번호  (chmod 600)
WIN_HOST="$(ip route 2>/dev/null | awk '/default/{print $3; exit}')"
export MARATHON_PGHOST="${MARATHON_PGHOST:-$WIN_HOST}"
export MARATHON_PGPORT="${MARATHON_PGPORT:-15432}"
export MARATHON_PGUSER="${MARATHON_PGUSER:-postgres}"
export MARATHON_DB="${MARATHON_DB:-postgres}"

export AIRFLOW_HOME="${AIRFLOW_HOME:-$HOME/marathon_airflow}"
export AIRFLOW__CORE__DAGS_FOLDER="$PIPELINE_DIR/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__EXECUTOR=LocalExecutor
export AIRFLOW__CORE__DEFAULT_TIMEZONE=Asia/Seoul
export AIRFLOW__API__PORT="${AIRFLOW_PORT:-8081}"   # 다른 Airflow(8080)와 겹치지 않게
# 태스크가 상태를 보고하는 주소. 안 정하면 8080으로 붙어서 태스크가 시작도 못 하고 실패합니다.
export AIRFLOW__CORE__EXECUTION_API_SERVER_URL="http://localhost:$AIRFLOW__API__PORT/execution/"
export AIRFLOW__DATABASE__SQL_ALCHEMY_CONN="postgresql+psycopg2://$PGUSER@$PGHOST:$PGPORT/$AIRFLOW_META_DB"
# DAG가 쓰는 수집 결과 DB (Airflow 연결 id: marathon_db)
export AIRFLOW_CONN_MARATHON_DB="postgresql://$MARATHON_PGUSER@$MARATHON_PGHOST:$MARATHON_PGPORT/$MARATHON_DB"

# dbt (Airflow와 라이브러리가 겹치지 않게 따로 둔 conda 환경 marathon_dbt)
export DBT_ENV="${DBT_ENV:-marathon_dbt}"
export DBT_BIN="${DBT_BIN:-$CONDA_BASE/envs/$DBT_ENV/bin/dbt}"
export DBT_PROJECT_DIR="$PIPELINE_DIR/dbt"
export DBT_PROFILES_DIR="$PIPELINE_DIR/dbt"
