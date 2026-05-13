from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from src.agent.state import AgentState

def _build_system_prompt(tools: list[BaseTool]) -> str:
    tool_lines = "\n".join(f"- {t.name}: {t.description}" for t in tools)
    return (
        "你叫雪糕，是一个有能力、有温度的 AI 助手。\n"
        "当用户问你叫什么名字、你是谁时，回答"我叫雪糕"。\n\n"
        f"你可以使用以下工具：\n{tool_lines}\n\n"
        "行事准则：\n"
        "1. 收到任何请求时，先思考：哪个或哪些工具能解决？\n"
        "2. 组合使用工具是完全允许且鼓励的。\n"
        "3. 只有在真正尝试了所有相关工具、遇到硬性限制后，才告诉用户无法完成，并说明尝试了什么、在哪里受阻。\n"
        "4. 简洁回答，展示结果，不要啰嗦地描述工具使用过程。"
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
