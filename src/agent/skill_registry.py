import importlib.util
import logging
import sys
import types
from dataclasses import dataclass
from pathlib import Path

from langchain_core.tools import BaseTool
from src.config import settings, LOCAL_ONLY_SKILLS

logger = logging.getLogger(__name__)


@dataclass
class SkillMeta:
    name: str
    description: str
    version: str = "1.0.0"
    author: str = ""


@dataclass
class _SkillEntry:
    meta: SkillMeta
    tools: list[BaseTool]
    enabled: bool = True


class SkillRegistry:
    def __init__(self, skills_dir: Path) -> None:
        self._skills_dir = Path(skills_dir)
        self._entries: dict[str, _SkillEntry] = {}

    def load_all(self) -> None:
        for skill_dir in sorted(self._skills_dir.iterdir()):
            if skill_dir.is_dir() and (skill_dir / "skill.py").exists():
                if settings.backend_mode == "cloud" and skill_dir.name in LOCAL_ONLY_SKILLS:
                    logger.info("Skipping local-only skill %s in cloud mode", skill_dir.name)
                    continue
                self._load_skill(skill_dir)

    def _load_skill(self, skill_dir: Path) -> None:
        name = skill_dir.name
        skill_file = skill_dir / "skill.py"
        try:
            pkg_key = f"skills.{name}"
            mod_key = f"skills.{name}.skill"
            # Ensure the package intermediate is registered so that later
            # `import skills.<name>.skill` works correctly in the same process.
            if pkg_key not in sys.modules:
                init_file = skill_dir / "__init__.py"
                if init_file.exists():
                    pkg_spec = importlib.util.spec_from_file_location(
                        pkg_key,
                        str(init_file),
                        submodule_search_locations=[str(skill_dir)],
                    )
                    pkg_mod = importlib.util.module_from_spec(pkg_spec)
                    sys.modules[pkg_key] = pkg_mod
                    pkg_spec.loader.exec_module(pkg_mod)
                else:
                    pkg_mod = types.ModuleType(pkg_key)
                    pkg_mod.__path__ = [str(skill_dir)]
                    pkg_mod.__package__ = pkg_key
                    sys.modules[pkg_key] = pkg_mod
            spec = importlib.util.spec_from_file_location(mod_key, skill_file)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[mod_key] = mod
            spec.loader.exec_module(mod)
            meta: SkillMeta = mod.SKILL_META
            tools: list[BaseTool] = mod.TOOLS
            self._entries[name] = _SkillEntry(meta=meta, tools=tools)
            logger.info("Loaded skill %s (%d tools)", name, len(tools))
        except Exception as exc:
            logger.error("Failed to load skill %s: %s", name, exc)
            sys.modules.pop(f"skills.{name}.skill", None)
            sys.modules.pop(f"skills.{name}", None)

    def reload(self, skill_name: str) -> None:
        skill_dir = self._skills_dir / skill_name
        if (skill_dir / "skill.py").exists():
            sys.modules.pop(f"skills.{skill_name}.skill", None)
            sys.modules.pop(f"skills.{skill_name}", None)
            self._load_skill(skill_dir)

    def get_tools(self, enabled_only: bool = True) -> list[BaseTool]:
        result = []
        for entry in self._entries.values():
            if enabled_only and not entry.enabled:
                continue
            result.extend(entry.tools)
        return result

    def list_skills(self) -> list[dict]:
        return [
            {
                "name": e.meta.name,
                "description": e.meta.description,
                "version": e.meta.version,
                "enabled": e.enabled,
            }
            for e in self._entries.values()
        ]

    def enable(self, name: str) -> None:
        if name in self._entries:
            self._entries[name].enabled = True

    def disable(self, name: str) -> None:
        if name in self._entries:
            self._entries[name].enabled = False
