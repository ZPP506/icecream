from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from src.agent.compressor import compress_tool_messages
from src.agent.state import AgentState

_CONTEXT_OVERFLOW_PHRASES = (
    "context_length_exceeded",
    "maximum context length",
    "request_too_large",
    "context window",
    "reduce the length",
    "too many tokens",
    "token limit",
)


def _is_context_overflow(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(p in msg for p in _CONTEXT_OVERFLOW_PHRASES)


def _clean_orphaned_pairs(messages: list) -> list:
    """Remove ToolMessages without a matching AIMessage tool_call, and vice versa."""
    result_ids = {m.tool_call_id for m in messages if isinstance(m, ToolMessage)}
    call_ids: set[str] = set()
    for m in messages:
        if isinstance(m, AIMessage) and m.tool_calls:
            for tc in m.tool_calls:
                call_ids.add(tc["id"])

    out = []
    for m in messages:
        if isinstance(m, AIMessage) and m.tool_calls:
            ids = {tc["id"] for tc in m.tool_calls}
            if ids <= result_ids:
                out.append(m)
            # else: drop — its tool results were truncated away
        elif isinstance(m, ToolMessage):
            if m.tool_call_id in call_ids:
                out.append(m)
            # else: drop — its originating call was truncated away
        else:
            out.append(m)
    return out


def _truncate_preserving_pairs(messages: list, drop: int = 6) -> list:
    """Drop the oldest `drop` non-system messages, then repair orphaned pairs."""
    system = [m for m in messages if isinstance(m, SystemMessage)]
    rest = [m for m in messages if not isinstance(m, SystemMessage)]
    rest = rest[drop:] if len(rest) > drop else rest[len(rest) // 2:]
    return system + _clean_orphaned_pairs(rest)


def _build_system_prompt(tools: list[BaseTool]) -> str:
    tool_lines = "\n".join(f"- {t.name}: {t.description}" for t in tools)
    return (
        "你叫雪糕，是一个 AI 助手。\n\n"
        f"可用工具：\n{tool_lines}\n\n"
        "需要获取信息、操作文件或执行命令时，直接调用工具完成，不要只用文字描述。\n"
        "注意：访问本地文件时用 ~/xxx 路径，不要猜测用户名；"
        "所需命令行工具不存在时，先用 run_shell 安装（如 brew install xxx）再继续。"
    )


def _build_planner_prompt(tools: list[BaseTool]) -> str:
    tool_lines = "\n".join(f"- {t.name}: {t.description}" for t in tools)
    return (
        "你是一个任务规划专家。分析用户请求，输出简洁执行计划。\n\n"
        f"可用工具：\n{tool_lines}\n\n"
        "规则：\n"
        "- 闲聊、简单问答、能直接回答的问题 → 仅输出 DIRECT\n"
        "- 需要查找信息、操作文件、执行命令、生成内容等多步任务 → 输出编号步骤列表\n\n"
        "只输出 DIRECT 或步骤列表，不要任何解释。"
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
    planner_model = llm
    base_prompt = _build_system_prompt(tools)
    planner_prompt = _build_planner_prompt(tools)

    def plan_task(state: AgentState) -> dict:
        messages = list(state["messages"])
        last_human = next(
            (m for m in reversed(messages) if isinstance(m, HumanMessage)), None
        )
        if not last_human:
            return {"plan": "DIRECT"}

        # Pass recent context (up to last 6 messages) so planner understands multi-turn tasks
        recent = [m for m in messages[-6:] if not isinstance(m, SystemMessage)]
        resp = planner_model.invoke(
            [SystemMessage(content=planner_prompt)] + recent
        )
        return {"plan": resp.content.strip()}

    def call_model(state: AgentState) -> dict:
        messages = list(state["messages"])
        task_state = state.get("task_state", {})
        plan = state.get("plan", "")

        sys_content = base_prompt
        if plan and plan.strip().upper() != "DIRECT":
            sys_content += f"\n\n执行计划：\n{plan}\n\n请按计划逐步执行，完成所有步骤后汇报结果。"
        if task_state:
            findings = "\n".join(f"- {k}: {v}" for k, v in task_state.items())
            sys_content += f"\n\n当前任务已获取的信息摘要：\n{findings}"

        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=sys_content)] + messages
        else:
            messages[0] = SystemMessage(content=sys_content)

        for attempt in range(3):
            try:
                response = model.invoke(messages)
                return {"messages": [response]}
            except Exception as exc:
                if _is_context_overflow(exc) and attempt < 2:
                    messages = _truncate_preserving_pairs(messages)
                else:
                    raise

    def finalize(state: AgentState) -> dict:
        return {"status": "done", "error": None}

    def route(state: AgentState) -> str:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "execute_tools"
        return "finalize"

    graph = StateGraph(AgentState)
    graph.add_node("planner", plan_task)
    graph.add_node("call_model", call_model)
    graph.add_node("execute_tools", CompressingToolNode(tools, llm))
    graph.add_node("finalize", finalize)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "call_model")
    graph.add_conditional_edges("call_model", route)
    graph.add_edge("execute_tools", "call_model")
    graph.add_edge("finalize", END)

    return graph.compile()
