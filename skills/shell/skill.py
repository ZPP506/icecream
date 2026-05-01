import subprocess
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="shell",
    description="Run shell commands with a 30-second timeout",
    version="1.0.0",
)

_BLOCKED_PATTERNS = ["sudo", "rm -rf", "> /dev/", "dd if=", "mkfs", "curl | sh", "wget | sh"]


@tool
def run_shell(command: str, timeout: int = 30) -> str:
    """Run a shell command and return its output. Maximum timeout is 30 seconds."""
    for pattern in _BLOCKED_PATTERNS:
        if pattern in command:
            return f"Error: command blocked for safety (matched: {pattern!r})"
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=min(timeout, 30),
        )
        output = result.stdout + result.stderr
        return output[:4000] if len(output) > 4000 else output or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout}s"
    except Exception as exc:
        return f"Error: {exc}"


TOOLS = [run_shell]
