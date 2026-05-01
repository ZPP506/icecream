import pytest
from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.tools import tool
from src.agent.graph import build_graph


@tool
def add_numbers(a: int, b: int) -> int:
    """Add two numbers and return the result."""
    return a + b


def _fake_llm(*responses):
    """Return a mock LLM that yields responses in sequence."""
    llm = MagicMock()
    call_count = [0]

    def invoke(messages):
        idx = min(call_count[0], len(responses) - 1)
        call_count[0] += 1
        return responses[idx]

    llm.bind_tools = MagicMock(return_value=llm)
    llm.invoke = invoke
    return llm


def test_graph_plain_response():
    llm = _fake_llm(AIMessage(content="Hello there."))
    graph = build_graph(llm=llm, tools=[])
    result = graph.invoke({
        "run_id": "r1", "session_id": "s1",
        "messages": [HumanMessage(content="hi")],
        "status": "running", "error": None,
    })
    assert result["status"] == "done"
    assert any(isinstance(m, AIMessage) for m in result["messages"])


def test_graph_tool_call_then_final_response():
    tool_call_msg = AIMessage(
        content="",
        tool_calls=[{
            "id": "call-1", "name": "add_numbers",
            "args": {"a": 3, "b": 4}, "type": "tool_call",
        }],
    )
    final_msg = AIMessage(content="3 + 4 = 7")
    llm = _fake_llm(tool_call_msg, final_msg)
    graph = build_graph(llm=llm, tools=[add_numbers])
    result = graph.invoke({
        "run_id": "r2", "session_id": "s2",
        "messages": [HumanMessage(content="what is 3+4?")],
        "status": "running", "error": None,
    })
    assert result["status"] == "done"
    message_types = [type(m).__name__ for m in result["messages"]]
    assert "ToolMessage" in message_types


def test_graph_raises_on_llm_error():
    llm = MagicMock()
    llm.bind_tools = MagicMock(return_value=llm)
    llm.invoke = MagicMock(side_effect=RuntimeError("LLM down"))
    graph = build_graph(llm=llm, tools=[])
    with pytest.raises(RuntimeError, match="LLM down"):
        graph.invoke({
            "run_id": "r3", "session_id": "s3",
            "messages": [HumanMessage(content="hi")],
            "status": "running", "error": None,
        })
