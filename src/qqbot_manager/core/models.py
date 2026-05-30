from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(slots=True)
class AIProvider:
    name: str
    kind: str
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    id: int | None = None


@dataclass(slots=True)
class Agent:
    name: str
    provider_id: int | None = None
    system_prompt: str = ""
    enabled: bool = True
    id: int | None = None


@dataclass(slots=True)
class WorkflowNode:
    agent_id: int
    name: str
    order_index: int
    handler: str = "placeholder"
    config: str = ""
    id: int | None = None


@dataclass(slots=True)
class QQBinding:
    agent_id: int
    qq_number: str
    display_name: str = ""
    enabled: bool = True
    id: int | None = None


@dataclass(slots=True)
class QQMessage:
    qq_number: str
    text: str
    timestamp: str = field(default_factory=utc_now_iso)


@dataclass(slots=True)
class OutboundQQMessage:
    qq_number: str
    text: str
    agent_id: int | None = None


@dataclass(slots=True)
class WorkflowResult:
    agent_id: int
    user_message: str
    node_outputs: list[str]
    reply: str
