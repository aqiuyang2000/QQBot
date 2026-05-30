from __future__ import annotations

from typing import Protocol

from qqbot_manager.core.models import OutboundQQMessage, QQMessage
from qqbot_manager.core.store import ConfigStore
from qqbot_manager.core.workflow import WorkflowEngine


class PrivateMessageChannel(Protocol):
    def send_private_message(self, qq_number: str, text: str) -> None:
        raise NotImplementedError


class MessageRouter:
    def __init__(self, store: ConfigStore, workflow: WorkflowEngine):
        self.store = store
        self.workflow = workflow

    def receive_from_qq(self, message: QQMessage) -> OutboundQQMessage:
        binding = self.store.find_qq_binding(message.qq_number)
        if binding is None:
            raise ValueError(f"QQ号未绑定智能体: {message.qq_number}")

        result = self.workflow.run(binding.agent_id, message.text)
        return OutboundQQMessage(qq_number=message.qq_number, text=result.reply, agent_id=binding.agent_id)

    def send_to_agent_bindings(self, agent_id: int, text: str, channel: PrivateMessageChannel) -> list[OutboundQQMessage]:
        agent = self.store.get_agent(agent_id)
        if agent is None:
            raise ValueError(f"智能体不存在: {agent_id}")

        bindings = [binding for binding in self.store.list_qq_bindings(agent_id) if binding.enabled]
        if not bindings:
            raise ValueError(f"智能体没有绑定可用QQ号: {agent.name}")

        outbound_messages = []
        for binding in bindings:
            channel.send_private_message(binding.qq_number, text)
            outbound_messages.append(OutboundQQMessage(qq_number=binding.qq_number, text=text, agent_id=agent_id))
        return outbound_messages
