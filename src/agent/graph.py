from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from src.agent.compressor import compress_tool_messages
from src.agent.state import AgentState


def _build_system_prompt(tools: list[BaseTool]) -> str:
    tool_lines = "\n".join(f"- {t.name}: {t.description}" for t in tools)
    return (
        "你叫雪糕，是一个 AI 助手。\n\n"
        f"可用工具：\n{tool_lines}\n\n"
        "注意：访问本地文件时用 ~/xxx 路径，不要猜测用户名；"
        "所需命令行工具不存在时，先用 run_shell 安装（如 brew install xxx）再继续。"
    )


class CompressingToolNode:
    """执行工具并将长结果压缩后再写入 context，同时更新 task_state。"""

    def __init__(self, tools: list[BaseTool], llm: BaseChatModel):
        self._node = ToolNode(tools)
        self._llm = llm

    async def __call__(self, state: AgentState) -> dict:
        result = await self._node.ainvoke(state)
        msgs = result.get("messages", [])
        task_state = dict(state.get("task_state", {}))

        tool_msgs = [m for m in msgs if isinstance(m, ToolMessage)]
        other_msgs = [m for m in msgs if not isinstance(m, ToolMessage)]

        compressed, updates = await compress_tool_messages(tool_msgs, self._llm)
        task_state.update(updates)

        return {"messages": other_msgs + compressed, "task_state": task_state}


def build_graph(llm: BaseChatModel, tools: list[BaseTool]):
    model = llm.bind_tools(tools) if tools else llm
    base_prompt = _build_system_prompt(tools)

    def call_model(state: AgentState) -> dict:
        messages = list(state["messages"])
        task_state = state.get("task_state", {})

        sys_content = base_prompt
        if task_state:
            findings = "\n".join(f"- {k}: {v}" for k, v in task_state.items())
            sys_content += f"\n\n当前任务已获取的信息摘要：\n{findings}"

        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=sys_content)] + messages
        else:
            messages[0] = SystemMessage(content=sys_content)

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
    graph.add_node("execute_tools", CompressingToolNode(tools, llm))
    graph.add_node("finalize", finalize)

    graph.set_entry_point("call_model")
    graph.add_conditional_edges("call_model", route)
    graph.add_edge("execute_tools", "call_model")
    graph.add_edge("finalize", END)

    return graph.compile()
