from __future__ import annotations

from qqbot_manager.core.models import WorkflowResult
from qqbot_manager.core.store import ConfigStore


class WorkflowEngine:
    def __init__(self, store: ConfigStore):
        self.store = store

    def run(self, agent_id: int, user_message: str) -> WorkflowResult:
        agent = self.store.get_agent(agent_id)
        if agent is None:
            raise ValueError(f"智能体不存在: {agent_id}")
        if not agent.enabled:
            raise ValueError(f"智能体已禁用: {agent.name}")

        node_outputs = [f"{node.name}节点处理完毕" for node in self.store.list_workflow_nodes(agent_id)]
        if not node_outputs:
            node_outputs = ["默认节点处理完毕"]

        reply_lines = [f"{agent.name} 已处理消息", f"用户消息: {user_message}", *node_outputs]
        return WorkflowResult(
            agent_id=agent_id,
            user_message=user_message,
            node_outputs=node_outputs,
            reply="\n".join(reply_lines),
        )
