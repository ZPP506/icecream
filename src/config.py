# src/config.py
import sys
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


def _meipass() -> Path | None:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return None


_BUNDLE = _meipass()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    deepseek_api_key: str = ""
    tavily_api_key: str = ""
    database_url: str = "data/agent.db"
    skills_dir: str = str(_BUNDLE / "skills") if _BUNDLE else "skills"
    workspace_dir: str = "workspace"
    agent_timeout_seconds: int = 1200
    log_level: str = "INFO"
    backend_mode: Literal["local", "cloud"] = "local"
    shell_timeout_seconds: int = 120
    connector_public_base_url: str = "https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent"
    connector_package_version: str = ""
    connector_oss_base_url: str = ""  # 若设置，.pkg 和 .tar.gz 从 OSS 直接下载

    @property
    def skills_path(self) -> Path:
        return Path(self.skills_dir)

    @property
    def workspace_path(self) -> Path:
        return Path(self.workspace_dir)

    @property
    def db_path(self) -> Path:
        return Path(self.database_url)


LOCAL_ONLY_SKILLS: frozenset[str] = frozenset({"file_ops", "shell", "reminders", "secrets", "speech_writer", "doc_parser"})

settings = Settings()
