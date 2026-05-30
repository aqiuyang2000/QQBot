import json
import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import request

from qqbot_manager.core.models import Agent, QQBinding, WorkflowNode
from qqbot_manager.core.router import MessageRouter
from qqbot_manager.core.store import ConfigStore
from qqbot_manager.core.workflow import WorkflowEngine
from qqbot_manager.integrations.qq import OneBotEventRouter, OneBotHttpChannel, OneBotWebhookServer


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    try:
        return sock.getsockname()[1]
    finally:
        sock.close()


class CapturingOneBotHandler(BaseHTTPRequestHandler):
    captured: list[dict] = []

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        self.__class__.captured.append({"path": self.path, "payload": json.loads(body.decode("utf-8"))})
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def log_message(self, format: str, *args: object) -> None:
        return


class OneBotWebhookIntegrationTests(unittest.TestCase):
    def test_webhook_private_message_replies_through_onebot_http(self):
        store = ConfigStore(":memory:")
        fake_server = None
        fake_thread = None
        webhook = None
        try:
            agent_id = store.save_agent(Agent(name="端到端智能体"))
            store.save_workflow_node(WorkflowNode(agent_id=agent_id, name="端到端节点", order_index=1))
            store.save_qq_binding(QQBinding(agent_id=agent_id, qq_number="30003"))

            CapturingOneBotHandler.captured = []
            fake_port = free_port()
            fake_server = ThreadingHTTPServer(("127.0.0.1", fake_port), CapturingOneBotHandler)
            fake_thread = threading.Thread(target=fake_server.serve_forever, daemon=True)
            fake_thread.start()

            channel = OneBotHttpChannel(f"http://127.0.0.1:{fake_port}")
            event_router = OneBotEventRouter(MessageRouter(store, WorkflowEngine(store)), channel)
            webhook_port = free_port()
            webhook = OneBotWebhookServer("127.0.0.1", webhook_port, event_router)
            webhook.start()

            payload = json.dumps(
                {"post_type": "message", "message_type": "private", "user_id": 30003, "message": "真实链路测试"},
                ensure_ascii=False,
            ).encode("utf-8")
            req = request.Request(
                f"http://127.0.0.1:{webhook_port}",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(req, timeout=5) as response:
                self.assertEqual(200, response.status)

            self.assertEqual("/send_private_msg", CapturingOneBotHandler.captured[0]["path"])
            self.assertEqual(30003, CapturingOneBotHandler.captured[0]["payload"]["user_id"])
            self.assertIn("端到端智能体", CapturingOneBotHandler.captured[0]["payload"]["message"])
            self.assertIn("端到端节点节点处理完毕", CapturingOneBotHandler.captured[0]["payload"]["message"])
        finally:
            if webhook is not None:
                webhook.stop()
            if fake_server is not None:
                fake_server.shutdown()
                fake_server.server_close()
            if fake_thread is not None:
                fake_thread.join(timeout=2)
            store.close()


if __name__ == "__main__":
    unittest.main()
