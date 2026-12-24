# WSL에서 `source api/scripts/env.sh`. DB 접속 값은 pipeline/scripts/env.sh 와 같이 씁니다.
API_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$API_DIR/../pipeline/scripts/env.sh"
export API_ENV="${API_ENV:-marathon_api}"
export PATH="$CONDA_BASE/envs/$API_ENV/bin:$PATH"
export MARATHON_CORS_ORIGINS="${MARATHON_CORS_ORIGINS:-http://localhost:3000}"
