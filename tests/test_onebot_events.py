import unittest

from qqbot_manager.core.models import Agent, QQBinding, WorkflowNode
from qqbot_manager.core.router import MessageRouter
from qqbot_manager.core.store import ConfigStore
from qqbot_manager.core.workflow import WorkflowEngine
from qqbot_manager.integrations.qq import MockQQChannel, OneBotEventRouter


class OneBotEventTests(unittest.TestCase):
    def setUp(self):
        self.store = ConfigStore(":memory:")
        self.agent_id = self.store.save_agent(Agent(name="QQ事件智能体"))
        self.store.save_workflow_node(WorkflowNode(agent_id=self.agent_id, name="私聊处理", order_index=1))
        self.store.save_qq_binding(QQBinding(agent_id=self.agent_id, qq_number="30003", display_name="Bob"))
        self.channel = MockQQChannel()
        self.event_router = OneBotEventRouter(MessageRouter(self.store, WorkflowEngine(self.store)), self.channel)

    def tearDown(self):
        self.store.close()

    def test_private_message_event_routes_to_bound_agent_and_replies(self):
        outbound = self.event_router.handle_event(
            {"post_type": "message", "message_type": "private", "user_id": 30003, "message": "帮我处理"}
        )

        self.assertIsNotNone(outbound)
        self.assertEqual("30003", outbound.qq_number)
        self.assertEqual("30003", self.channel.sent_messages[0][0])
        self.assertIn("QQ事件智能体", self.channel.sent_messages[0][1])
        self.assertIn("私聊处理节点处理完毕", self.channel.sent_messages[0][1])

    def test_non_private_message_event_is_ignored(self):
        outbound = self.event_router.handle_event(
            {"post_type": "message", "message_type": "group", "user_id": 30003, "message": "群消息"}
        )

        self.assertIsNone(outbound)
        self.assertEqual([], self.channel.sent_messages)


if __name__ == "__main__":
    unittest.main()
