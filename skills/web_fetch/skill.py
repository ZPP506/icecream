from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="web_fetch",
    description="Fetch and extract the main text content from a URL",
    version="1.0.0",
)


@tool
def web_fetch(url: str) -> str:
    """Fetch a web page and return its readable text content (up to 8000 chars)."""
    import httpx
    from bs4 import BeautifulSoup
    try:
        resp = httpx.get(url, follow_redirects=True, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        return text[:8000] if len(text) > 8000 else text
    except Exception as exc:
        return f"Fetch error: {exc}"


TOOLS = [web_fetch]
