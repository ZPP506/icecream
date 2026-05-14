import json
import time
from dataclasses import dataclass, field, asdict
from typing import Annotated, Literal
from typing_extensions import TypedDict, NotRequired
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    run_id: str
    session_id: str
    messages: Annotated[list[BaseMessage], add_messages]
    status: Literal["running", "done", "error"]
    error: str | None
    task_state: NotRequired[dict]
    plan: NotRequired[str]


@dataclass
class AgentEvent:
    type: Literal["tool_call", "tool_result", "assistant_delta", "done", "error"]
    run_id: str
    name: str | None = None
    input: dict | None = None
    output: str | None = None
    content: str | None = None
    message: str | None = None
    duration_ms: int | None = None
    timestamp: int = field(default_factory=lambda: int(time.time() * 1000))

    def to_sse(self) -> str:
        return f"data: {json.dumps(asdict(self))}\n\n"
