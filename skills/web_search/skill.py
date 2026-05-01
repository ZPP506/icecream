from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="web_search",
    description="Search the web for current information using Tavily",
    version="1.0.0",
)


@tool
def web_search(query: str) -> str:
    """Search the web for current information. Returns top results with sources."""
    try:
        from tavily import TavilyClient
        from src.config import settings
        client = TavilyClient(api_key=settings.tavily_api_key)
        response = client.search(query=query, max_results=5)
        results = response.get("results", [])
        if not results:
            return "No results found."
        return "\n\n".join(
            f"**{r['title']}**\n{r['content']}\nSource: {r['url']}"
            for r in results
        )
    except Exception as exc:
        return f"Search error: {exc}"


TOOLS = [web_search]
