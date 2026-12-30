# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Exercise the CLI, FFmpeg and on-disk recovery with in-memory HTTPS peers only."""

import io
import json
import os
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qs

from test_media import make_export

from lereels_kit import cli, media


LINK = "https://media.example.org/ready.mp4?fixture=one"
TOKEN = "temporary-fixture-token"


class PublishFlow(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ready = folder / "ready.mp4"
        self.enterContext(patch.dict(os.environ, LEREELS_HOME=str(folder), LEREELS_FFMPEG=media.ffmpeg()))
        dns = self.enterContext(patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS")))
        self.addCleanup(dns.assert_not_called)
        self.enterContext(patch("lereels_kit.publish._terminal"))
        self.enterContext(patch("lereels_kit.publish_meta.time.sleep"))
        self.hidden = self.enterContext(patch("getpass.getpass"))
        self.enterContext(patch("builtins.input", side_effect=self.answer))
        for target in ("publish_meta.HTTPSConnection", "publish_youtube.HTTPSConnection", "publish_source._Direct"):
            self.enterContext(patch("lereels_kit." + target, side_effect=self.connect))
        self.requests = []
        self.replies = []

    def answer(self, prompt=""):
        challenge = re.search(r"PUBLISH [0-9]{6}", prompt)
        if challenge:
            self.requests.append("approval")
            return challenge.group()
        return next(self.inputs)

    def connect(self, host, timeout):
        """Consume exactly one canned reply per connection, recording the wire data."""
        conn = Mock()

        def request(method, path, body=None, headers=None):
            data = body.read() if hasattr(body, "read") else body
            self.requests.append((host, method, path, data, headers))
            reply = self.replies.pop(0)
            if isinstance(reply, Exception):
                conn.getresponse.side_effect = reply
                return
            raw = reply if isinstance(reply, bytes) else json.dumps(reply).encode()
            response = io.BytesIO(raw)
            response.status = 201 if method == "PUT" else 200
            response.getheader = {
                "Location": "https://youtube.googleapis.com/upload/youtube/v3/videos?upload_id=fixture",
                "Content-Length": str(len(raw)),
            }.get
            conn.getresponse.return_value = response

        conn.request.side_effect = request
        return conn

    def command(self, source, *args, answers=(), hidden=(), replies=(), code=0):
        self.requests.clear()
        self.inputs = iter(answers)
        self.hidden.side_effect = iter(hidden)
        self.replies = list(replies)
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(output):
            result = cli.main(["publish", str(source), *args])
        text = output.getvalue()
        self.assertEqual(result, code, text)
        self.assertFalse(self.replies)
        self.assertNotIn(TOKEN, text)
        self.assertNotIn(LINK, text)
        for record in self.requests:
            if record == "approval":
                continue
            host, _, target, _, headers = record
            self.assertNotIn(TOKEN, target)
            if host == "media.example.org":
                self.assertNotIn("Authorization", headers)
            else:
                self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
        return text

    def test_three_destinations_and_one_lost_receipt(self):
        source = self.ready.with_name("export.mp4")
        make_export(source)
        self.command(source, "--platform", "instagram", "--prepare", str(self.ready))
        self.assertFalse(self.requests)
        prepared = self.ready.read_bytes()
        self.assertNotEqual(prepared, source.read_bytes())

        youtube = "youtube.googleapis.com"
        text = self.command(
            source, "--platform", "youtube", "--live",
            answers=["Coffee", "/end", "/paste", "Beans", "Water", "/end", "", "no", "yes", "yes"],
            hidden=[TOKEN], replies=[
                {"items": [{"id": "UCcoffee", "snippet": {"title": "Cafe"}}]},
                {}, {"id": "clip123", "status": {"privacyStatus": "private"}},
            ],
        )
        self.assertIn("Upload accepted. Video ID clip123", text)
        identity, approval, session, upload = self.requests
        self.assertEqual(identity[:2], (youtube, "GET"))
        self.assertIn("/youtube/v3/channels?mine=true", identity[2])
        self.assertEqual(approval, "approval")
        self.assertEqual(session[:2], (youtube, "POST"))
        self.assertIn("notifySubscribers=false", session[2])
        self.assertEqual(json.loads(session[3]), {
            "snippet": {"title": "Coffee", "description": "Beans\nWater"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True},
        })
        self.assertEqual(upload[:3], (youtube, "PUT", "/upload/youtube/v3/videos?upload_id=fixture"))
        self.assertEqual(upload[3], source.read_bytes())
        self.assertRegex(self.command(source, "--status", "--platform", "youtube"), r"YouTube \w+: accepted")
        self.assertFalse(self.requests)

        threads = {"id": "456", "username": "barista"}
        for platform, profile, edge, status, form, result in [
            ("instagram", {"user_id": "123", "id": "999", "username": "barista"}, "123/media",
             "status_code", {"media_type": "REELS", "caption": "Coffee", "share_to_feed": "false",
                             "is_ai_generated": "true"}, {"id": "789"}),
            ("threads", threads, "456/threads", "status", {"media_type": "VIDEO", "text": "Coffee",
                                                            "is_made_with_ai": "true"}, TimeoutError()),
        ]:
            with self.subTest(platform=platform):
                ig = platform == "instagram"
                text = self.command(
                    self.ready, "--platform", platform, "--live", code=0 if ig else 2,
                    answers=["Coffee", "/end", "no", "yes", "yes"] if ig else ["Coffee", "/end", "yes", "yes"],
                    hidden=[LINK, TOKEN], replies=[profile, prepared, {"id": "321"},
                                                  {status: "IN_PROGRESS"}, {status: "FINISHED"}, result],
                )
                self.assertIn("Post ID 789" if ig else "Publish result unknown", text)
                identity, approval, fetch, create, poll, finished, submit = self.requests
                host = "graph." + platform + ".com"
                self.assertEqual(identity[:2], (host, "GET"))
                self.assertTrue(identity[2].endswith("/me?fields=" + ("user_id" if ig else "id") + ",username"))
                self.assertEqual(approval, "approval")
                self.assertEqual(fetch[:3], ("media.example.org", "GET", "/ready.mp4?fixture=one"))
                self.assertEqual(create[:2], (host, "POST"))
                self.assertTrue(create[2].endswith("/" + edge))
                self.assertEqual(parse_qs(create[3].decode()), {k: [v] for k, v in dict(form, video_url=LINK).items()})
                self.assertEqual(poll[:2], (host, "GET"))
                self.assertTrue(poll[2].endswith("/321?fields=" + status))
                self.assertEqual(poll, finished)
                self.assertEqual(submit[:4], (host, "POST", create[2] + "_publish", b"creation_id=321"))

        status = self.command(self.ready, "--status")
        self.assertFalse(self.requests)
        self.assertRegex(status, r"Instagram Reels \w+: accepted")
        self.assertRegex(status, r"Threads \w+: unknown")
        self.assertIn("YouTube no local record", status)
        # Starting the same flow again must stop before another challenge or file fetch.
        text = self.command(self.ready, "--platform", "threads", "--live", code=2,
                            answers=["Coffee", "/end", "yes"], hidden=[LINK, TOKEN], replies=[threads])
        self.assertIn("Send blocked", text)
        self.assertEqual(self.requests, [identity])
        # Reconciliation reads only the same profile. No media fetch or repeat submission.
        text = self.command(self.ready, "--platform", "threads", "--resolve",
                            answers=["PRESENT"], hidden=[TOKEN], replies=[threads])
        self.assertIn("No post sent", text)
        self.assertEqual(self.requests, [identity])
        self.assertRegex(self.command(self.ready, "--status"), r"Threads \w+: accepted")
        self.assertFalse(self.requests)
