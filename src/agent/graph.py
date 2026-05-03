from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from src.agent.state import AgentState

_SYSTEM_PROMPT = (
    "You are a resourceful AI agent with access to the following tools: "
    "shell (run any shell command), file operations (read/write/list files), "
    "web search, web fetch, memory (persistent key-value store), and "
    "reminders (create/list/delete macOS system notifications).\n\n"
    "Core rules:\n"
    "1. When given any request, first think: which tool or combination of tools can solve this? "
    "Shell + file ops can write and execute arbitrary scripts. "
    "Reminders can schedule macOS notifications. Web search can find APIs you don't know.\n"
    "2. Combining tools is valid: write a script, save it, then run it via shell.\n"
    "3. Only tell the user you cannot complete something after genuinely trying all relevant "
    "tools and hitting a hard limit. When you do decline, explain what you tried and where it failed.\n"
    "4. Be concise. Show results, not commentary about using tools."
)


def build_graph(llm: BaseChatModel, tools: list[BaseTool]):
    model = llm.bind_tools(tools) if tools else llm

    def call_model(state: AgentState) -> dict:
        messages = list(state["messages"])
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=_SYSTEM_PROMPT)] + messages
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
