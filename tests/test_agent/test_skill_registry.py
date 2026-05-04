import pytest
from pathlib import Path
from src.agent.skill_registry import SkillRegistry, SkillMeta


@pytest.fixture
def skills_dir(tmp_path: Path) -> Path:
    skill_dir = tmp_path / "hello_skill"
    skill_dir.mkdir()
    (skill_dir / "skill.py").write_text(
        'from langchain_core.tools import tool\n'
        'from src.agent.skill_registry import SkillMeta\n'
        'SKILL_META = SkillMeta(name="hello_skill", description="test", version="1.0.0")\n'
        '@tool\n'
        'def say_hello(name: str) -> str:\n'
        '    """Say hello."""\n'
        '    return f"Hello, {name}!"\n'
        'TOOLS = [say_hello]\n'
    )
    return tmp_path


def test_load_all_finds_skill(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    assert len(registry.list_skills()) == 1
    assert registry.list_skills()[0]["name"] == "hello_skill"


def test_get_tools_returns_tools(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    tools = registry.get_tools()
    assert len(tools) == 1
    assert tools[0].name == "say_hello"


def test_disable_hides_tools(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    registry.disable("hello_skill")
    assert registry.get_tools(enabled_only=True) == []


def test_enable_restores_tools(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    registry.disable("hello_skill")
    registry.enable("hello_skill")
    assert len(registry.get_tools(enabled_only=True)) == 1


def test_broken_skill_does_not_crash_registry(tmp_path: Path):
    bad = tmp_path / "bad_skill"
    bad.mkdir()
    (bad / "skill.py").write_text("raise RuntimeError('broken')\n")
    registry = SkillRegistry(tmp_path)
    registry.load_all()  # must not raise
    assert registry.list_skills() == []


def test_cloud_mode_excludes_local_only_skills(tmp_path, monkeypatch):
    # Create fake file_ops and web_search skills
    for skill_name in ("file_ops", "web_search"):
        skill_dir = tmp_path / skill_name
        skill_dir.mkdir()
        (skill_dir / "__init__.py").write_text("")
        (skill_dir / "skill.py").write_text(
            f"""
from src.agent.skill_registry import SkillMeta
from langchain_core.tools import tool

SKILL_META = SkillMeta(name="{skill_name}", description="{skill_name} desc")

@tool
def dummy_{skill_name}(x: str) -> str:
    "dummy"
    return x

TOOLS = [dummy_{skill_name}]
"""
        )

    monkeypatch.setenv("BACKEND_MODE", "cloud")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    import src.agent.skill_registry as sr_mod
    reload(sr_mod)

    from src.agent.skill_registry import SkillRegistry
    reg = SkillRegistry(tmp_path)
    reg.load_all()

    tools = reg.get_tools()
    tool_names = [t.name for t in tools]
    assert "dummy_web_search" in tool_names
    assert "dummy_file_ops" not in tool_names
