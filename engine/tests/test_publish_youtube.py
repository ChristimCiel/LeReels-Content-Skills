# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Exercise the YouTube wire format and all failure paths without opening a socket."""

import io
import json
import tempfile
import traceback
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from lereels_kit import publish_youtube as yt

TOKEN = "temporary-test-token"
URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&upload_id=test-session"
CHANNEL = {"id": "UCchannel", "snippet": {"title": "Coffee Club"}}


def reply(status, data=None, location=None):
    response = mock.Mock(status=status)
    response.getheader.return_value = location
    response.read.return_value = data if isinstance(data, bytes) else json.dumps(data).encode()
    return response


class YouTube(unittest.TestCase):
    def setUp(self):
        self.connect = self.enterContext(mock.patch.object(yt, "HTTPSConnection"))
        self.client = self.connect.return_value
        self.video = Path(self.enterContext(tempfile.TemporaryDirectory())) / "snapshot.mp4"
        self.video.write_bytes(b"mp4 mock data")
        self.output = self.enterContext(redirect_stdout(io.StringIO()))

    def upload(self, *responses):
        self.client.getresponse.side_effect = responses
        return yt.publish(TOKEN, self.video, "Coffee", "First\nSecond", "unlisted", False, True)

    def test_validate_offline(self):
        for choice in ("private", "unlisted", "public"):
            yt.validate("a" * 100, "é" * 5000, choice, True, False)
        settings = ["Title", "", "private", True, False]
        for i, bad in [(0, " "), (0, "a" * 101), (0, "A\nB"), (0, "A<"), (1, "b" * 5001), (1, ">"), (1, "\x1b[A"),
                       (2, ""), (3, None), (4, 0)]:
            with self.subTest(field=i), self.assertRaises(yt.YouTubeError):
                yt.validate(*settings[:i], bad, *settings[i + 1:])
        self.connect.assert_not_called()

    def test_resolve_only_an_authenticated_single_channel(self):
        self.client.getresponse.return_value = reply(200, {"items": [CHANNEL]})
        self.assertEqual(yt.identity(TOKEN), ("UCchannel", "Coffee Club"))
        req = self.client.request.call_args
        self.assertEqual(req.args[0], "GET")
        self.assertIn("mine=true", req.args[1])
        self.assertNotIn(TOKEN, req.args[1])
        self.assertEqual(req.kwargs["headers"]["Authorization"], f"Bearer {TOKEN}")
        for bad in [{"items": []}, {"items": [CHANNEL, CHANNEL]}, {"items": [CHANNEL], "nextPageToken": "more"},
                    {"items": [{"id": "id", "snippet": {"title": "test\x1b[2J"}}]}, {"items": [None]}, [], b"bad"]:
            self.client.getresponse.return_value = reply(200, bad)
            with self.assertRaises(yt.YouTubeError):
                yt.identity(TOKEN)
        self.assertTrue(all(call.args[0] == "GET" for call in self.client.request.call_args_list))

    def test_streams_once_and_reports_actual_visibility(self):
        def capture(method, target, *, body, headers):
            self.assertNotIn(TOKEN, target)
            self.assertEqual(headers["Authorization"], f"Bearer {TOKEN}")
            self.assertEqual(headers["Content-Length"], str(len(body) if method == "POST" else self.video.stat().st_size))
            if method == "POST":
                self.assertIn("uploadType=resumable", target)
                self.assertIn("notifySubscribers=false", target)
                self.assertEqual(headers["X-Upload-Content-Type"], "video/mp4")
                self.assertEqual(headers["X-Upload-Content-Length"], str(self.video.stat().st_size))
                self.assertEqual(json.loads(body), {
                    "snippet": {"title": "Coffee", "description": "First\nSecond"},
                    "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
                })
            else:
                self.assertEqual(method, "PUT")
                self.assertEqual(target, URL.removeprefix("https://www.googleapis.com"))
                self.assertEqual(headers["Content-Type"], "video/mp4")
                self.assertEqual(body.read(), self.video.read_bytes())

        self.client.request.side_effect = capture
        result = {"id": "film_123-ab", "status": {"privacyStatus": "private", "uploadStatus": "uploaded"}}
        self.assertEqual(self.upload(reply(200, location=URL), reply(201, result)), "film_123-ab")
        self.assertEqual([call.args[0] for call in self.connect.call_args_list], [yt.HOST, "www.googleapis.com"])
        self.assertEqual(self.client.close.call_count, 2)
        self.assertIn("private", self.output.getvalue())
        self.assertIn("requested unlisted", self.output.getvalue())
        self.assertNotIn("test-session", self.output.getvalue())
        self.assertNotIn(TOKEN, self.output.getvalue())

    def test_destination_must_be_an_exact_google_upload_session(self):
        for bad in [None, "http:" + URL[6:], URL.replace(".com", ".com.example"), URL.replace(".com", ".com@localhost"),
                    URL.replace(".com", ".com:8080"), URL.replace("videos", "other"), URL.split("?")[0],
                    URL + "\n", URL + "#bad", "https://[bad"]:
            with self.subTest(destination=bad), self.assertRaises(yt.YouTubeError):
                self.upload(reply(200, location=bad))
        self.assertTrue(all(call.args[0] == "POST" for call in self.client.request.call_args_list))

    def test_missing_visibility_never_claims_publication(self):
        session = URL.replace("www.googleapis.com", yt.HOST)
        video = self.upload(reply(200, location=session), reply(200, {"id": "test1"}))
        self.assertEqual(video, "test1")
        self.assertIn("unknown", self.output.getvalue())
        self.assertIn("Studio", self.output.getvalue())

    def test_rejects_bad_token_and_empty_media_before_contacting_google(self):
        for bad in [None, "", "Bearer abc", "abc\r\n"]:
            with self.assertRaises(yt.YouTubeError):
                yt.identity(bad)
        self.video.write_bytes(b"")
        with self.assertRaises(yt.YouTubeError):
            self.upload()
        self.connect.assert_not_called()

    def test_no_retry_or_error_body_disclosure(self):
        for status in (301, 400, 401, 403, 429, 500):
            self.client.reset_mock()
            with self.assertRaises(yt.YouTubeError) as error:
                self.upload(reply(status, {"message": TOKEN}, URL))
            self.assertNotIn(TOKEN, str(error.exception))
            self.assertEqual(self.client.request.call_count, 1)

    def test_unconfirmed_write_never_repeats_or_discloses_the_session(self):
        for failure in [OSError(TOKEN), KeyboardInterrupt(), reply(308, location=URL), reply(503, {"error": TOKEN}),
                        reply(201, b"bad"), reply(201, {"id": "bad id"}), reply(201, {"id": "id", "status": {"uploadStatus": "failed"}})]:
            self.client.reset_mock()
            try:
                self.upload(reply(200, location=URL), failure)
            except yt.YouTubeError as error:
                self.assertIn("Studio", str(error))
                self.assertNotIn(TOKEN, traceback.format_exc())
                self.assertNotIn("test-session", traceback.format_exc())
            else:
                self.fail("An incomplete upload must not report success")
            self.assertEqual([call.args[0] for call in self.client.request.call_args_list], ["POST", "PUT"])
