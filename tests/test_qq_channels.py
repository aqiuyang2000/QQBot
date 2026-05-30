import json
import unittest
from urllib import request

from qqbot_manager.integrations.qq import MockQQChannel, OneBotHttpChannel


class QQChannelTests(unittest.TestCase):
    def test_mock_channel_records_sent_messages(self):
        channel = MockQQChannel()

        channel.send_private_message("10001", "你好")

        self.assertEqual([("10001", "你好")], channel.sent_messages)

    def test_onebot_channel_builds_send_private_msg_request(self):
        captured = {}

        def fake_opener(req, timeout):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["headers"] = dict(req.header_items())
            captured["payload"] = json.loads(req.data.decode("utf-8"))

            class Response:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def read(self):
                    return b'{"status":"ok"}'

            return Response()

        channel = OneBotHttpChannel("http://127.0.0.1:3000", access_token="secret", opener=fake_opener)

        channel.send_private_message("10001", "你好")

        self.assertEqual("http://127.0.0.1:3000/send_private_msg", captured["url"])
        self.assertEqual("POST", captured["method"])
        self.assertEqual("Bearer secret", captured["headers"]["Authorization"])
        self.assertEqual({"user_id": 10001, "message": "你好"}, captured["payload"])


if __name__ == "__main__":
    unittest.main()
