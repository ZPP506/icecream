import sys
from importlib import reload


def test_cloud_mode_expands_local_proxy_tools(tmp_path, monkeypatch):
    local_proxy_dir = tmp_path / "local_proxy"
    local_proxy_dir.mkdir()
    (local_proxy_dir / "__init__.py").write_text("")
    (local_proxy_dir / "skill.py").write_text(
        """
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(name="local_proxy", description="proxy")

@tool
def read_file(path: str) -> str:
    "read"
    return path

TOOLS = [read_file]
"""
    )

    monkeypatch.setenv("BACKEND_MODE", "cloud")
    import src.config as cfg_mod
    reload(cfg_mod)
    import src.agent.skill_registry as sr_mod
    reload(sr_mod)

    registry = sr_mod.SkillRegistry(tmp_path)
    registry.load_all()
    skills = registry.list_skills()
    names = [s["name"] for s in skills]
    assert "read_file" in names
    assert "local_proxy" not in names

    # Clean up sys.modules so subsequent tests import from the real skills dir,
    # not the temp directory created by this test.
    sys.modules.pop("skills.local_proxy.skill", None)
    sys.modules.pop("skills.local_proxy", None)
