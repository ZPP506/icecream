import asyncio
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage

_THRESHOLD = 500

_PROMPT = (
    "将以下工具返回内容提炼为关键信息，150字以内。\n"
    "必须保留：文件路径、错误信息、关键数字、人名、日期、URL。其余内容摘要即可。\n\n"
    "工具：{tool_name}\n内容：{result}\n\n关键信息："
)


async def compress_tool_result(tool_name: str, result: str, llm: BaseChatModel) -> str:
    if len(result) <= _THRESHOLD:
        return result
    prompt = _PROMPT.format(tool_name=tool_name, result=result[:4000])
    resp = await llm.ainvoke(prompt)
    return resp.content.strip()


async def compress_tool_messages(
    messages: list[ToolMessage], llm: BaseChatModel
) -> tuple[list[ToolMessage], dict]:
    """压缩一批 ToolMessage，并行执行。返回压缩后的消息列表和 task_state 更新。"""
    long_idxs = [
        i for i, m in enumerate(messages)
        if len(str(m.content)) > _THRESHOLD
    ]

    if not long_idxs:
        return messages, {}

    summaries = await asyncio.gather(*[
        compress_tool_result(messages[i].name or "tool", str(messages[i].content), llm)
        for i in long_idxs
    ])

    task_state_updates: dict = {}
    result = list(messages)
    for idx, summary in zip(long_idxs, summaries):
        msg = messages[idx]
        key = f"{msg.name or 'tool'}_{msg.tool_call_id[:6]}"
        task_state_updates[key] = summary
        result[idx] = ToolMessage(
            content=summary,
            tool_call_id=msg.tool_call_id,
            name=msg.name,
            id=msg.id,
        )

    return result, task_state_updates
