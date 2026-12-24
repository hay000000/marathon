"""설정은 환경 변수에서 읽습니다 (pipeline/scripts/env.sh 와 같은 이름)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MARATHON_", extra="ignore")

    pghost: str = "localhost"
    pgport: int = 15432
    pguser: str = "postgres"
    pgpassword: str | None = None  # 비우면 libpq가 ~/.pgpass 를 읽습니다
    db: str = "postgres"
    cors_origins: str = "http://localhost:3000"  # 쉼표로 여러 개

    @property
    def database_url(self) -> URL:
        return URL.create("postgresql+psycopg", username=self.pguser, password=self.pgpassword or None,
                          host=self.pghost, port=self.pgport, database=self.db)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
