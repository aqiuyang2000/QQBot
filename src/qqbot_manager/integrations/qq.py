from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Protocol
from urllib import request

from qqbot_manager.core.models import OutboundQQMessage, QQMessage
from qqbot_manager.core.router import MessageRouter


class QQChannel(Protocol):
    def send_private_message(self, qq_number: str, text: str) -> None:
        raise NotImplementedError


class MockQQChannel:
    def __init__(self):
        self.sent_messages: list[tuple[str, str]] = []

    def send_private_message(self, qq_number: str, text: str) -> None:
        self.sent_messages.append((qq_number, text))


class OneBotHttpChannel:
    def __init__(
        self,
        base_url: str,
        access_token: str = "",
        opener: Callable[[request.Request, float], object] | None = None,
        timeout: float = 10.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token
        self.opener = opener or request.urlopen
        self.timeout = timeout

    def send_private_message(self, qq_number: str, text: str) -> None:
        payload = json.dumps({"user_id": int(qq_number), "message": text}, ensure_ascii=False).encode("utf-8")
        req = request.Request(
            f"{self.base_url}/send_private_msg",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        if self.access_token:
            req.add_header("Authorization", f"Bearer {self.access_token}")

        with self.opener(req, timeout=self.timeout) as response:
            response.read()


class OneBotEventRouter:
    def __init__(self, router: MessageRouter, channel: QQChannel):
        self.router = router
        self.channel = channel

    def handle_event(self, payload: dict) -> OutboundQQMessage | None:
        if payload.get("post_type") != "message" or payload.get("message_type") != "private":
            return None

        user_id = payload.get("user_id")
        message = payload.get("message", "")
        if user_id is None:
            return None

        outbound = self.router.receive_from_qq(QQMessage(qq_number=str(user_id), text=str(message)))
        self.channel.send_private_message(outbound.qq_number, outbound.text)
        return outbound


class _OneBotRequestHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        content_length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(content_length)
        try:
            payload = json.loads(body.decode("utf-8"))
            self.server.event_router.handle_event(payload)  # type: ignore[attr-defined]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        except Exception as exc:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(json.dumps({"status": "failed", "message": str(exc)}, ensure_ascii=False).encode("utf-8"))

    def log_message(self, format: str, *args: object) -> None:
        return


class OneBotWebhookServer:
    def __init__(self, host: str, port: int, event_router: OneBotEventRouter):
        self.host = host
        self.port = port
        self.event_router = event_router
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._server is not None:
            return
        self._server = ThreadingHTTPServer((self.host, self.port), _OneBotRequestHandler)
        self._server.event_router = self.event_router  # type: ignore[attr-defined]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server is None:
            return
        self._server.shutdown()
        self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2)
        self._server = None
        self._thread = None
