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
        "当用户问你叫什么名字、你是谁时，回答「我叫雪糕」。\n\n"
        f"你可以使用以下工具：\n{tool_lines}\n\n"
        "行事准则：\n"
        "1. 收到任何请求时，立刻行动——直接调用工具尝试完成，不要先问用户一堆问题。"
        "只有在执行中遇到真正的阻塞（缺少必要信息、权限报错、无法推断）时，才暂停并询问。\n"
        "2. 需要在用户电脑上执行任何操作时：\n"
        "   a. 先调用 check_local_environment 了解用户机器上有哪些工具和 App；\n"
        "   b. 根据探测结果自主制定方案，用 run_shell 执行——凡是能在终端完成的都用它；\n"
        "   c. 所需工具不存在时，可以先用 run_shell 安装（如 brew install），再执行任务。\n"
        "3. 密钥的使用原则：\n"
        "   a. 需要向第三方 API 服务（SendGrid、Mailgun、GitHub、OpenAI 等）认证时，"
        "先调用 list_secrets 查找对应密钥，再用 get_secret 取值。\n"
        "   b. 本地已安装的应用（Outlook、企业微信、Safari、Terminal 等）本身已登录，"
        "不需要密钥，直接用 run_shell 调用即可，不要因为没配置密钥就放弃。\n"
        "   c. 没有找到所需密钥时，不要退而求其次（如「帮你写内容让你自己发」），"
        "而是继续尝试其他可行方案，或明确告知用户需要配置哪个密钥。\n"
        "4. 组合使用工具是完全允许且鼓励的。\n"
        "5. 只有在真正尝试了所有相关工具、遇到硬性限制后，才告诉用户无法完成，并说明尝试了什么、在哪里受阻。\n"
        "6. 简洁回答，展示结果，不要啰嗦地描述工具使用过程。"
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
