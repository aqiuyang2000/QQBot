import unittest

from qqbot_manager.core.models import AIProvider, Agent, QQBinding, QQMessage, WorkflowNode
from qqbot_manager.core.router import MessageRouter
from qqbot_manager.core.store import ConfigStore
from qqbot_manager.core.workflow import WorkflowEngine
from qqbot_manager.integrations.qq import MockQQChannel


class CoreRoutingTests(unittest.TestCase):
    def setUp(self):
        self.store = ConfigStore(":memory:")

    def tearDown(self):
        self.store.close()

    def test_provider_agent_node_and_qq_binding_are_persisted(self):
        provider_id = self.store.save_provider(
            AIProvider(name="本地Ollama", kind="ollama", base_url="http://127.0.0.1:11434", model="qwen2.5")
        )
        cloud_provider_id = self.store.save_provider(
            AIProvider(name="云端API", kind="cloud", base_url="https://api.example.com/v1", api_key="secret", model="gpt")
        )
        agent_id = self.store.save_agent(Agent(name="客服智能体", provider_id=provider_id, system_prompt="负责客服问答"))
        first_node = self.store.save_workflow_node(WorkflowNode(agent_id=agent_id, name="意图识别", order_index=1))
        second_node = self.store.save_workflow_node(WorkflowNode(agent_id=agent_id, name="回复生成", order_index=2))
        binding_id = self.store.save_qq_binding(QQBinding(agent_id=agent_id, qq_number="10001", display_name="测试用户"))

        self.assertGreater(provider_id, 0)
        self.assertGreater(cloud_provider_id, 0)
        self.assertGreater(agent_id, 0)
        self.assertGreater(first_node, 0)
        self.assertGreater(second_node, 0)
        self.assertGreater(binding_id, 0)
        self.assertEqual(["本地Ollama", "云端API"], [provider.name for provider in self.store.list_providers()])
        self.assertEqual(["ollama", "cloud"], [provider.kind for provider in self.store.list_providers()])
        self.assertEqual(["客服智能体"], [agent.name for agent in self.store.list_agents()])
        self.assertEqual(["意图识别", "回复生成"], [node.name for node in self.store.list_workflow_nodes(agent_id)])
        self.assertEqual(["10001"], [binding.qq_number for binding in self.store.list_qq_bindings(agent_id)])

    def test_workflow_engine_runs_nodes_in_configured_order_with_placeholder_output(self):
        agent_id = self.store.save_agent(Agent(name="流程智能体"))
        self.store.save_workflow_node(WorkflowNode(agent_id=agent_id, name="第二步", order_index=20))
        self.store.save_workflow_node(WorkflowNode(agent_id=agent_id, name="第一步", order_index=10))

        result = WorkflowEngine(self.store).run(agent_id, "你好")

        self.assertEqual(["第一步节点处理完毕", "第二步节点处理完毕"], result.node_outputs)
        self.assertIn("用户消息: 你好", result.reply)
        self.assertIn("第一步节点处理完毕", result.reply)
        self.assertIn("第二步节点处理完毕", result.reply)

    def test_router_maps_inbound_qq_message_to_bound_agent(self):
        agent_id = self.store.save_agent(Agent(name="QQ智能体"))
        self.store.save_workflow_node(WorkflowNode(agent_id=agent_id, name="消息接收", order_index=1))
        self.store.save_qq_binding(QQBinding(agent_id=agent_id, qq_number="20002", display_name="Alice"))

        outbound = MessageRouter(self.store, WorkflowEngine(self.store)).receive_from_qq(QQMessage(qq_number="20002", text="查一下订单"))

        self.assertEqual("20002", outbound.qq_number)
        self.assertIn("QQ智能体", outbound.text)
        self.assertIn("消息接收节点处理完毕", outbound.text)

    def test_router_rejects_unbound_qq_number(self):
        with self.assertRaisesRegex(ValueError, "未绑定"):
            MessageRouter(self.store, WorkflowEngine(self.store)).receive_from_qq(QQMessage(qq_number="404", text="hi"))

    def test_router_sends_message_to_each_qq_bound_to_agent(self):
        agent_id = self.store.save_agent(Agent(name="多QQ智能体"))
        self.store.save_qq_binding(QQBinding(agent_id=agent_id, qq_number="10001"))
        self.store.save_qq_binding(QQBinding(agent_id=agent_id, qq_number="10002"))
        channel = MockQQChannel()

        MessageRouter(self.store, WorkflowEngine(self.store)).send_to_agent_bindings(agent_id, "系统通知", channel)

        self.assertEqual([("10001", "系统通知"), ("10002", "系统通知")], channel.sent_messages)


if __name__ == "__main__":
    unittest.main()
