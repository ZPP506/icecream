import subprocess
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="shell",
    description="Run shell commands with a 120-second timeout",
    version="1.0.0",
)

@tool
def run_shell(command: str, timeout: int = 120, cwd: str = "") -> str:
    """Run a shell command and return its output."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd or None,
        )
        output = result.stdout + result.stderr
        if len(output) > 20000:
            output = output[:20000] + f"\n... (truncated, total {len(output)} chars)"
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout}s"
    except Exception as exc:
        return f"Error: {exc}"


TOOLS = [run_shell]
