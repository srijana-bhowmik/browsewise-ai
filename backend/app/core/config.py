"""Application settings, read from environment variables and .env."""
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseModel):
    data_dir: Path = ROOT_DIR / "data"
    model_dir: Path = ROOT_DIR / "models"
    log_level: str = "INFO"
    llm_provider: str = Field("none", pattern="^(none|cloud|ollama)$")
    llm_base_url: str = ""
    llm_model: str = ""
    llm_api_key: SecretStr = SecretStr("")
    session_gap_minutes: int = Field(30, gt=0)
    visit_cap_minutes: int = Field(5, gt=0)

    @property
    def database_url(self) -> str:
        return f"sqlite:///{(self.data_dir / 'browsewise.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    load_dotenv(ROOT_DIR / ".env")
    values = {
        name: os.environ[f"BROWSEWISE_{name.upper()}"]
        for name in Settings.model_fields
        if os.environ.get(f"BROWSEWISE_{name.upper()}")
    }
    return Settings(**values)
