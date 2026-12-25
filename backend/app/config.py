from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "backend/data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    app_env: Literal["development", "production", "test"] = "development"
    app_port: int = Field(8001, ge=1, le=65535)
    database_path: Path = DATA / "docpilot.db"
    upload_dir: Path = DATA / "uploads"
    deepseek_api_key: SecretStr = SecretStr("")
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    rag_api_url: str = "http://knowledge-dango-backend:8000/api/retrieval/search"
    rag_internal_token: SecretStr = SecretStr("")
    rag_auth_header: Literal["Authorization", "X-Internal-Token", "X-Internal-API-Token"] = (
        "Authorization"
    )
    agent_max_rounds: int = Field(5, ge=1, le=10)
    agent_total_timeout_seconds: float = Field(60, gt=0, le=180)
    tool_timeout_seconds: float = Field(15, gt=0, le=60)
    max_tool_result_chars: int = Field(12000, ge=128, le=24000)
    max_upload_mb: int = Field(5, ge=1, le=10)
    cors_origin: str = "http://localhost:5173"
    rate_limit: int = Field(240, ge=1)

    @property
    def demo(self):
        return self.app_env != "production" and not configured(self.deepseek_api_key)


def configured(secret: SecretStr):
    return bool(secret.get_secret_value().strip()) and not secret.get_secret_value().startswith(
        "replace_"
    )


class Problem(Exception):
    def __init__(self, message: str, status=400):
        self.status = status
        super().__init__(message)
