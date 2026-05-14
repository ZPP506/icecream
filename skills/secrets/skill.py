import json
import os
from pathlib import Path

from langchain_core.tools import tool

from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="secrets",
    description="本地密钥/账号管理（list / get / set / delete）",
    version="1.0.0",
)

SECRETS_FILE = Path.home() / ".icecream" / "secrets.json"


def _load() -> dict:
    if not SECRETS_FILE.exists():
        return {}
    try:
        with SECRETS_FILE.open(encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save(data: dict) -> None:
    SECRETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with SECRETS_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.chmod(SECRETS_FILE, 0o600)


@tool
def list_secrets() -> str:
    """列出用户配置的所有密钥名称和描述，以 JSON 数组返回（不含实际值）。"""
    data = _load()
    result = [{"name": k, "description": v.get("description", "")} for k, v in data.items()]
    return json.dumps(result, ensure_ascii=False)


@tool
def get_secret(name: str) -> str:
    """获取指定名称的密钥值。"""
    data = _load()
    entry = data.get(name)
    if entry is None:
        return f"未找到密钥: {name}"
    return entry.get("value", "")


@tool
def set_secret(name: str, value: str, description: str = "") -> str:
    """添加或更新一个密钥。"""
    data = _load()
    data[name] = {"value": value, "description": description}
    _save(data)
    return f"密钥 '{name}' 已保存"


@tool
def delete_secret(name: str) -> str:
    """删除指定名称的密钥。"""
    data = _load()
    if name not in data:
        return f"密钥 '{name}' 不存在"
    del data[name]
    _save(data)
    return f"密钥 '{name}' 已删除"


TOOLS = [list_secrets, get_secret, set_secret, delete_secret]
