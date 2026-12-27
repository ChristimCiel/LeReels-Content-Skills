# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Exercise the API sequence with local responses. Never contact an account or media host."""

import json
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs

from lereels_kit import publish_meta as meta

VIDEO = "https://cdn.example.org/reel.mp4?expires=60&signature=private-value"
USER = "1234"
TOKEN = "fixture-only"
CAPTION = "Coffee + tea & 25% more #cafe"


class MetaPublishing(unittest.TestCase):
    def setUp(self):
        self.connect = self.enterContext(patch.object(meta, "HTTPSConnection"))
        self.sleep = self.enterContext(patch.object(meta.time, "sleep"))
        self.requests = []
        self.replies = []

        def connect(host, timeout):
            def send(method, path, *, body, headers):
                self.assertEqual(headers["Authorization"], f"Bearer {TOKEN}")
                self.assertNotIn(TOKEN, path)
                self.assertNotIn("signature", path)
                if body:
                    self.assertNotIn(TOKEN.encode(), body)
                self.requests.append((host, method, path, parse_qs(body.decode()) if body else {}))

            self.assertTrue(0 < timeout <= 30)
            status, data = self.replies.pop(0)
            conn = Mock()
            conn.request.side_effect = send
            if isinstance(data, BaseException):
                conn.getresponse.side_effect = data
            else:
                reply = conn.getresponse.return_value
                reply.status = status
                reply.read.return_value = data if isinstance(data, bytes) else json.dumps(data).encode()
            return conn

        self.connect.side_effect = connect

    def test_instagram_login_uses_professional_id_and_waits_for_finished(self):
        self.replies = [
            (200, {"data": [{"id": "456", "user_id": USER, "username": "my.name"}]}),
            (200, {"id": "83"}), (200, {"status_code": "IN_PROGRESS"}), (200, {"status_code": "FINISHED"}), (200, {"id": "87"}),
        ]
        self.assertEqual(meta.identity("instagram", TOKEN), (USER, "my.name"))
        result = meta.publish("instagram", TOKEN, USER, VIDEO, CAPTION, share_to_feed=True, made_with_ai=True)
        self.assertEqual(result, "87")
        self.assertEqual([x.args[0] for x in self.sleep.call_args_list], [30, 60])
        self.assertEqual({r[0] for r in self.requests}, {"graph.instagram.com"})
        self.assertEqual([r[1:] for r in self.requests], [
            ("GET", "/v27.0/me?fields=user_id,username", {}),
            ("POST", "/v27.0/1234/media", {"video_url": [VIDEO], "media_type": ["REELS"], "caption": [CAPTION],
                                          "share_to_feed": ["true"], "is_ai_generated": ["true"]}),
            ("GET", "/v27.0/83?fields=status_code", {}),
            ("GET", "/v27.0/83?fields=status_code", {}),
            ("POST", "/v27.0/1234/media_publish", {"creation_id": ["83"]}),
        ])

    def test_threads_uses_its_own_host_fields_and_labels(self):
        self.replies = [
            (200, {"id": 1234, "username": "coffee_tea"}), (200, {"id": 123}),
            (200, {"status": "FINISHED"}), (200, {"id": 234567890123456789}),
        ]
        self.assertEqual(meta.identity("threads", TOKEN), (USER, "coffee_tea"))
        self.assertEqual(meta.publish("threads", TOKEN, USER, VIDEO, CAPTION, made_with_ai=True), "234567890123456789")
        self.assertEqual({r[0] for r in self.requests}, {"graph.threads.com"})
        self.assertEqual([r[1:] for r in self.requests], [
            ("GET", "/v1.0/me?fields=id,username", {}),
            ("POST", "/v1.0/1234/threads", {"video_url": [VIDEO], "media_type": ["VIDEO"], "text": [CAPTION], "is_made_with_ai": ["true"]}),
            ("GET", "/v1.0/123?fields=status", {}),
            ("POST", "/v1.0/1234/threads_publish", {"creation_id": ["123"]}),
        ])

    def test_invalid_input_stops_before_connecting(self):
        for url in [
            "http://cdn.example.org/video", "file:///video", "https://user:pass@cdn.example.org/video",
            "https://cdn.example.org:9000/video", "https://cdn.example.org/#secret", "https://localhost/video",
            "https://127.0.0.1/video", "https://[::1]/video", "https://[broken/video", "https://192.168.1.1/video",
            "https://printer.local/video", "https://intranet/video", "https://cdn.example.org/\nvideo",
        ]:
            with self.subTest(url=url), self.assertRaises(meta.MetaError):
                meta.publish("instagram", TOKEN, USER, url, CAPTION)
        for args in [("instagram", "bad\r\nheader", USER), ("other", TOKEN, USER), ("threads", TOKEN, "1/media")]:
            with self.assertRaises(meta.MetaError):
                meta.publish(*args, VIDEO, CAPTION)
        for platform, caption in [("instagram", "a" * 2201), ("instagram", "@one " * 21), ("instagram", "#one " * 31), ("threads", "x" * 501)]:
            with self.assertRaises(meta.MetaError):
                meta.publish(platform, TOKEN, USER, VIDEO, caption)
        with self.assertRaises(meta.MetaError):
            meta.publish("threads", TOKEN, USER, VIDEO, CAPTION, share_to_feed=True)
        with self.assertRaises(meta.MetaError):
            meta.publish("instagram", TOKEN, USER, VIDEO, "Test " + TOKEN)
        with self.assertRaises(meta.MetaError):
            meta.publish("threads", TOKEN, USER, VIDEO, "Test\x1b")
        self.connect.assert_not_called()

    def test_identity_failures_are_safe_to_display_and_redirects_not_followed(self):
        private = f"{TOKEN} {VIDEO}"
        for reply in [
            (302, private), (401, private), (429, private), (400, {"error": private}), (200, {"error": private}),
            (200, private.encode()), (200, TimeoutError(private)), (200, {"data": []}), (200, {"data": [{}, {}]}),
            (200, {"username": "unsafe\nname", "user_id": USER}), (200, {"username": "name", "id": USER}),
        ]:
            self.replies = [reply]
            with self.assertRaises(meta.MetaError) as error:
                meta.identity("instagram", TOKEN)
            self.assertNotIn(TOKEN, str(error.exception))
            self.assertNotIn("private-value", str(error.exception))

    def test_processing_failure_or_unknown_status_never_publishes(self):
        for status in ("ERROR", "EXPIRED", "PUBLISHED", "unknown", None):
            self.replies = [(200, {"id": "123"}), (200, {"status_code": status})]
            with self.assertRaises(meta.MetaError):
                meta.publish("instagram", TOKEN, USER, VIDEO, "")
            self.assertEqual(self.requests[-2][-1]["share_to_feed"], ["false"])
            self.assertEqual(self.requests[-1][1], "GET")

    def test_status_checks_are_bounded(self):
        self.replies = [(200, {"id": "123"})] + [(200, {"status": "IN_PROGRESS"})] * 5
        with self.assertRaisesRegex(meta.MetaError, "still processing"):
            meta.publish("threads", TOKEN, USER, VIDEO, CAPTION)
        self.assertEqual(self.sleep.call_count, 5)
        self.assertEqual([r[1] for r in self.requests], ["POST"] + ["GET"] * 5)

    def test_missing_publish_receipt_cannot_trigger_a_second_write(self):
        for last in [(200, TimeoutError(VIDEO)), (200, KeyboardInterrupt()), (200, {}), (503, TOKEN), (200, {"id": "invalid"})]:
            self.replies = [(200, {"id": "123"}), (200, {"status": "FINISHED"}), last]
            with self.assertRaisesRegex(meta.MetaError, "result unknown") as error:
                meta.publish("threads", TOKEN, USER, VIDEO, CAPTION)
            self.assertNotIn(TOKEN, str(error.exception))
            self.assertNotIn("private-value", str(error.exception))
            self.assertEqual([r[1] for r in self.requests[-3:]], ["POST", "GET", "POST"])

    def test_returning_from_sleep_late_cannot_publish(self):
        self.replies = [(200, {"id": "123"})]
        with patch.object(meta.time, "monotonic", side_effect=[0, 0, 301]), self.assertRaisesRegex(meta.MetaError, "still processing"):
            meta.publish("threads", TOKEN, USER, VIDEO, CAPTION)
        self.assertEqual(len(self.requests), 1)


if __name__ == "__main__":
    unittest.main()
