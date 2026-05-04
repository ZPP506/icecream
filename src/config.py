# src/config.py
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    deepseek_api_key: str = ""
    tavily_api_key: str = ""
    database_url: str = "data/agent.db"
    skills_dir: str = "skills"
    workspace_dir: str = "workspace"
    agent_timeout_seconds: int = 600
    log_level: str = "INFO"
    backend_mode: Literal["local", "cloud"] = "local"

    @property
    def skills_path(self) -> Path:
        return Path(self.skills_dir)

    @property
    def workspace_path(self) -> Path:
        return Path(self.workspace_dir)

    @property
    def db_path(self) -> Path:
        return Path(self.database_url)


settings = Settings()

LOCAL_ONLY_SKILLS: frozenset[str] = frozenset({"file_ops", "shell"})
