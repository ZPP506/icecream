from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from src.agent.state import AgentState

def _build_system_prompt(tools: list[BaseTool]) -> str:
    tool_lines = "\n".join(f"- {t.name}: {t.description}" for t in tools)
    return (
        f"You are a resourceful AI agent with access to these tools:\n{tool_lines}\n\n"
        "Core rules:\n"
        "1. When given any request, first think: which tool or combination of tools can solve this?\n"
        "2. Combining tools is valid and encouraged.\n"
        "3. Only tell the user you cannot complete something after genuinely trying all relevant "
        "tools and hitting a hard limit. When you do decline, explain what you tried and where it failed.\n"
        "4. Be concise. Show results, not commentary about using tools."
    )


def build_graph(llm: BaseChatModel, tools: list[BaseTool]):
    model = llm.bind_tools(tools) if tools else llm
    system_prompt = _build_system_prompt(tools)

    def call_model(state: AgentState) -> dict:
        messages = list(state["messages"])
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=system_prompt)] + messages
        response = model.invoke(messages)
        return {"messages": [response]}

    def finalize(state: AgentState) -> dict:
        return {"status": "done", "error": None}

    def route(state: AgentState) -> str:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "execute_tools"
        return "finalize"

    graph = StateGraph(AgentState)
    graph.add_node("call_model", call_model)
    graph.add_node("execute_tools", ToolNode(tools))
    graph.add_node("finalize", finalize)

    graph.set_entry_point("call_model")
    graph.add_conditional_edges("call_model", route)
    graph.add_edge("execute_tools", "call_model")
    graph.add_edge("finalize", END)

    return graph.compile()
