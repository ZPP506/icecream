# src/config.py
import sys
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse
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
    agent_timeout_seconds: int = 600
    log_level: str = "INFO"
    backend_mode: Literal["local", "cloud"] = "local"
    connector_token: str = "dev-connector-token"
    connector_ws_url: str = "ws://127.0.0.1:8000/ws/connector"
    connector_api_base_url: str = ""
    connector_id: str = "default"
    default_connector_id: str = "default"
    connector_heartbeat_seconds: int = 10
    shell_timeout_seconds: int = 30
    connector_public_base_url: str = "https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent"
    connector_package_version: str = ""
    expose_connector_token_in_installer: bool = True

    @property
    def skills_path(self) -> Path:
        return Path(self.skills_dir)

    @property
    def workspace_path(self) -> Path:
        return Path(self.workspace_dir)

    @property
    def db_path(self) -> Path:
        return Path(self.database_url)

    @property
    def connector_api_base(self) -> str:
        explicit = self.connector_api_base_url.strip()
        if explicit:
            return explicit.rstrip("/")
        parsed = urlparse(self.connector_ws_url)
        scheme = "https" if parsed.scheme == "wss" else "http"
        host = parsed.netloc or "127.0.0.1:8000"
        return f"{scheme}://{host}"


LOCAL_ONLY_SKILLS: frozenset[str] = frozenset({"file_ops", "shell", "reminders"})

settings = Settings()
