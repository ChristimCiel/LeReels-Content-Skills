# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Exercise the actual command dispatcher with fake account and publishing calls."""

import getpass
import io
import re
import runpy
import tempfile
import unittest
import warnings
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from lereels_kit import cli, publish

ROOT = Path(__file__).resolve().parents[2]
TOKEN = "temporary-test-token"
LINK = "https://media.example.org/clip.mp4?sig=example"
VIDEO = ["Title", "/end", r"Line 1\nLine 2", "/end", "", "no", "yes"]


class Publishing(unittest.TestCase):
    def setUp(self):
        def fake(target, value=None):
            return self.enterContext(patch(target, return_value=value))

        self.out = self.enterContext(redirect_stdout(io.StringIO()))
        self.errors = self.enterContext(redirect_stderr(io.StringIO()))
        self.input = fake("builtins.input")
        self.hidden = fake("getpass.getpass", TOKEN)
        self.phone = fake("socket.getaddrinfo")
        self.phone.side_effect = AssertionError("Unexpected network")
        self.terminal = fake("lereels_kit.publish._terminal")
        self.meta = fake("lereels_kit.publish_meta.identity", ("123", "testprofile"))
        self.channel = fake("lereels_kit.publish_youtube.identity", ("UCtest", "Coffee"))
        self.upload = fake("lereels_kit.publish_youtube.publish", "video-id")
        self.post = fake("lereels_kit.publish_meta.publish", "567")
        self.verify = fake("lereels_kit.publish_source.verify")
        self.inspect = fake("lereels_kit.publish_media.inspect", "29 s")
        self.prepare = fake("lereels_kit.publish_media.prepare", "29 s")
        fake("secrets.randbelow", 42)
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fake("lereels_kit.media.home", folder / "home")
        self.path = folder / "my coffee.mp4"
        self.path.write_bytes(b"offline fixture")

    def tearDown(self):
        self.phone.assert_not_called()
        for value in (TOKEN, LINK, "?sig=example"):
            self.assertNotIn(value, self.out.getvalue() + self.errors.getvalue())

    def command(self, platform, *options, file=True):
        return cli.main(["publish", *([str(self.path)] if file else []), "--platform", platform, *options])

    def no_send(self):
        self.post.assert_not_called()
        self.upload.assert_not_called()

    def test_setup_check_and_copy_are_offline(self):
        for platform in publish.GUIDES:
            self.assertEqual(self.command(platform, file=False), 0)
            self.assertEqual(self.command(platform), 0)
        self.assertEqual(self.command("threads", "--prepare", "new.mp4"), 0)
        self.prepare.assert_called_once()
        self.terminal.assert_not_called()
        self.hidden.assert_not_called()
        self.meta.assert_not_called()
        self.channel.assert_not_called()
        self.no_send()

    def test_rehearse_all_choices_without_secrets_or_side_effects(self):
        for platform, replies in [("youtube", VIDEO), ("threads", ["Draft", "/end", "yes"]),
                                  ("instagram", ["/end", "no", "no"])]:
            self.input.side_effect = replies
            self.assertEqual(self.command(platform, "--rehearse"), 0)
        self.assertIn("Visibility: private", self.out.getvalue())
        self.hidden.assert_not_called()
        self.no_send()

    def test_account_only_reads_one_profile(self):
        self.assertEqual(self.command("instagram", "--check-account", file=False), 0)
        self.assertEqual(self.command("youtube", "--check-account", file=False), 0)
        self.assertEqual(self.command("threads", "--check-account"), 2)
        self.assertEqual(self.command("youtube", "--live", file=False), 2)
        self.meta.assert_called_once_with("instagram", TOKEN)
        self.channel.assert_called_once_with(TOKEN)
        self.inspect.assert_not_called()
        self.no_send()

    def test_no_tokens_as_options_and_no_ambiguous_live_switch(self):
        for options in [("--token", TOKEN), ("--live", "--rehearse"), ("--live", "--prepare", "x.mp4"), ("--li",)]:
            with self.assertRaises(SystemExit) as exc:
                self.command("youtube", *options)
            self.assertEqual(exc.exception.code, 2)
        self.hidden.assert_not_called()
        self.no_send()

    def test_fail_closed_if_the_terminal_cannot_hide_entry(self):
        with patch("sys.stdin.isatty", return_value=False), self.assertRaises(publish.Problem):
            REAL_TERMINAL()

        def fallback(*args):
            warnings.warn("No private input", getpass.GetPassWarning)
            return TOKEN

        self.hidden.side_effect = fallback
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.assertEqual(self.command("instagram", "--check-account", file=False), 2)
        self.meta.assert_not_called()
        self.no_send()

    def test_reject_common_credential_mixups(self):
        for platform, value in (("youtube", "THAA" + "0" * 25), ("threads", "IGAA" + "0" * 25),
                                ("instagram", "ya29." + "t" * 21), ("threads", "a" * 32),
                                ("youtube", "1//" + "test" * 8), ("instagram", "a bad value"), ("youtube", "")):
            self.hidden.return_value = value
            self.assertEqual(self.command(platform, "--check-account", file=False), 2)
        self.channel.assert_not_called()
        self.meta.assert_not_called()
        self.no_send()

    def test_private_post_text_and_invalid_links_are_rejected(self):
        for text in [LINK, "Bearer " + TOKEN, "a\x1b[2J", "ya29." + "x" * 18]:
            self.input.side_effect = ["Draft", text, "/end", "no"]
            self.assertEqual(self.command("threads", "--live"), 2)
        self.hidden.assert_not_called()
        self.hidden.return_value = "http://localhost/private"
        self.input.side_effect = ["Hi", "/end", "no"]
        self.assertEqual(self.command("threads", "--live"), 2)
        self.meta.assert_not_called()
        self.no_send()

    def test_failed_or_wrong_account_and_rejected_approval(self):
        self.channel.side_effect = RuntimeError(TOKEN)
        self.input.side_effect = VIDEO
        self.assertEqual(self.command("youtube", "--live"), 2)
        self.channel.side_effect = None
        for approval in [["no"], ["yes", ""], ["yes", "yes"], ["yes", "PUBLISH 000041"], [KeyboardInterrupt]]:
            self.input.side_effect = VIDEO + approval
            self.assertEqual(self.command("youtube", "--live"), 1)
        self.no_send()

    def test_different_bytes_stop_before_meta_write(self):
        self.hidden.side_effect = [LINK, TOKEN]
        self.input.side_effect = ["Caption", "/end", "yes", "yes", "PUBLISH 000042"]
        self.verify.side_effect = publish.Problem("File differs.")
        self.assertEqual(self.command("threads", "--live"), 2)
        self.verify.assert_called_once_with(LINK, self.path.stat().st_size, publish._digest(self.path))
        self.no_send()

    def test_one_meta_post_per_confirmation(self):
        for platform, settings in [("instagram", ["yes", "no"]), ("threads", ["yes"])]:
            self.hidden.side_effect = [LINK, TOKEN]
            self.input.side_effect = ["Nice", "no", "yes", "/end", *settings, "yes", "PUBLISH 000042"]
            self.assertEqual(self.command(platform, "--live"), 0)
            self.post.assert_called_once_with(platform, TOKEN, "123", LINK, caption="Nice\nno\nyes",
                                              share_to_feed=platform == "instagram", made_with_ai=platform == "threads")
            self.post.reset_mock()
        self.upload.assert_not_called()

    def test_unterminated_post_text_never_reaches_settings_or_credentials(self):
        self.input.side_effect = REAL_INPUT
        with patch.object(publish, "_choice") as choice, patch.object(publish, "_review") as review:
            for platform, text in [
                ("instagram", "活動公告\n是\n否\n"),
                ("threads", "Draft\nyes\n"),
                ("threads", "/paste\nDraft\n\nno\n"),
                ("youtube", "Title\nDescription\npublic\nyes\nno\n"),
                ("youtube", "Title\nExtra title line\n/end\n/end\npublic\nyes\nno\n"),
                ("youtube", "Title\n/end\nDescription\n公開\n否\n是\n"),
            ]:
                for args in [("--rehearse", "--lang", "zh"), ("--rehearse",), ("--live",)]:
                    with self.subTest(platform=platform, args=args), patch("sys.stdin", io.StringIO(text)):
                        self.assertEqual(self.command(platform, *args), 2)
            choice.assert_not_called()
            review.assert_not_called()
        self.assertIn("未讀到 /end", self.out.getvalue())
        self.assertIn("Missing /end", self.out.getvalue())
        self.assertNotIn("活動公告", self.out.getvalue())
        self.hidden.assert_not_called()
        self.meta.assert_not_called()
        self.channel.assert_not_called()
        self.no_send()

    def test_choice_like_lines_stay_in_text_until_end(self):
        for platform, text, settings, expected in [
            ("instagram", "活動公告\n是\n否", ["否", "是"], dict(share_to_feed=False, made_with_ai=True)),
            ("threads", "News\n\nyes", ["no"], dict(share_to_feed=False, made_with_ai=False)),
            ("youtube", "Details\npublic\nno\nyes", ["", "yes", "no"],
             dict(title="Title", visibility="private", made_for_kids=True, synthetic=False)),
        ]:
            title = ["Title", "/end"] if platform == "youtube" else []
            expected["description" if title else "caption"] = text
            for lang in ("zh", "en"):
                for prefix in ([], ["/paste"]):
                    with self.subTest(platform=platform, lang=lang, prefix=prefix), patch.object(publish, "_review") as review:
                        self.input.side_effect = [*title, *prefix, *text.split("\n"), "/end", *settings]
                        self.assertEqual(self.command(platform, "--rehearse", "--lang", lang), 0)
                        self.assertEqual(review.call_args.args[3], expected)
        self.hidden.assert_not_called()
        self.no_send()

    def test_rehearsal_cancellation_is_offline_in_both_languages(self):
        with patch.object(publish, "_review") as review:
            for lang, notice in [("zh", "已取消演練。未登入"), ("en", "Rehearsal cancelled. Nothing sent")]:
                for answers in [["Draft", KeyboardInterrupt], ["/paste", "Draft", KeyboardInterrupt],
                                ["Draft", "/end", "取消"], ["Draft", "/end", EOFError]]:
                    with self.subTest(lang=lang, answers=answers):
                        self.input.side_effect = answers
                        begin = self.out.tell()
                        self.assertEqual(self.command("instagram", "--rehearse", "--lang", lang), 1)
                        self.assertIn(notice, self.out.getvalue()[begin:])
            review.assert_not_called()
        self.hidden.assert_not_called()
        self.no_send()

    def test_multiline_text_weighted_emoji_and_cancelled_permission(self):
        self.input.side_effect = ["/paste", "旅途", "", "Coffee ☕", "/end", "是"]
        self.assertEqual(self.command("threads", "--rehearse"), 0)
        self.assertIn("旅途\n\nCoffee ☕", self.out.getvalue())
        for caption, code in [("水" * 496 + "📷", 0), ("水" * 497 + "📷", 2),
                              ("🌏" * 125, 0), ("👩‍💻" * 46, 2), ("a" * 498 + "☕️", 2)]:
            self.input.side_effect = [caption, "/end", "no"]
            self.assertEqual(self.command("threads", "--rehearse"), code)
        self.hidden.side_effect = [LINK, TOKEN]
        self.input.side_effect = ["Hi", "/end", "否", "yes", ""]
        self.assertEqual(self.command("threads", "--live"), 1)
        self.verify.assert_not_called()
        self.no_send()

    def test_two_successes_then_unknown_reconcile_only_one_destination(self):
        def send(platform):
            settings = {"youtube": VIDEO, "instagram": ["Hi", "/end", "no", "no"], "threads": ["Hi", "/end", "no"]}
            self.input.side_effect = settings[platform] + ["yes", "PUBLISH 000042"]
            self.hidden.side_effect = [TOKEN] if platform == "youtube" else [LINK, TOKEN]
            return self.command(platform, "--live")

        self.assertEqual(send("youtube"), 0)
        self.assertEqual(send("instagram"), 0)
        self.post.side_effect = TimeoutError(TOKEN)
        self.assertEqual(send("threads"), 2)
        self.assertEqual(cli.main(["publish", str(self.path), "--status"]), 0)
        status = self.out.getvalue().split("Local records")[-1]
        self.assertEqual(status.count("accepted"), 2)
        self.assertIn("unknown", status)
        for platform in publish.GUIDES:
            self.assertEqual(send(platform), 2)
        self.assertEqual(self.post.call_count, 2)
        self.hidden.side_effect = [TOKEN, TOKEN]
        self.input.side_effect = ["", "VERIFIED ABSENT"]
        self.assertEqual(self.command("threads", "--resolve"), 1)
        self.assertEqual(self.command("threads", "--resolve"), 0)
        self.post.side_effect = None
        self.assertEqual(send("threads"), 0)
        self.assertEqual(self.post.call_count, 3)
        self.upload.assert_called_once()
        folder = self.path.parent / "home" / "publishing"
        self.assertEqual(len(list(folder.iterdir())), 3)
        for record in folder.iterdir():
            self.assertEqual(record.read_bytes(), b"accepted")
            self.assertEqual(record.stat().st_mode & 0o777, 0o600)
            for name in (TOKEN, LINK, self.path.name, "testprofile", "UCtest", "Hi"):
                self.assertNotIn(name, record.name)

    def test_approval_is_bound_to_the_file(self):
        answers = iter(VIDEO + ["yes", "PUBLISH 000042"])

        def replace_file(prompt):
            if "PUBLISH" in prompt:
                self.path.write_bytes(b"new contents")
            return next(answers)

        self.input.side_effect = replace_file
        self.assertEqual(self.command("youtube", "--live"), 2)
        self.no_send()

    def test_upload_only_the_private_copy_then_remove_it(self):
        self.input.side_effect = VIDEO + ["yes", "PUBLISH 000042"]
        sent = []

        def accept(token, path, **settings):
            sent.append(path.read_bytes())
            return "video-id"

        self.upload.side_effect = accept
        self.assertEqual(self.command("youtube", "--live"), 0)
        self.assertEqual(sent, [self.path.read_bytes()])
        snapshot = self.upload.call_args.args[1]
        self.assertNotEqual(snapshot, self.path)
        self.assertFalse(snapshot.exists())
        self.upload.assert_called_once_with(TOKEN, snapshot, title="Title", description="Line 1\nLine 2", visibility="private",
                                            made_for_kids=False, synthetic=True)
        self.post.assert_not_called()

    def test_unknown_result_is_never_retried_or_echoed(self):
        self.input.side_effect = VIDEO + ["yes", "PUBLISH 000042"]
        self.upload.side_effect = OSError(TOKEN)
        self.assertEqual(self.command("youtube", "--live"), 2)
        self.upload.assert_called_once()
        self.assertFalse(self.upload.call_args.args[1].exists())

    def test_bilingual_guide_examples_and_links(self):
        commands = []
        for path in [ROOT / "docs/publishing.md", ROOT / "docs/zh-TW/publishing.md"]:
            text = path.read_text("utf-8")
            for link in re.findall(r'(?:\]\(|src=")([^)"#]+)', text):
                if not link.startswith("https://"):
                    self.assertTrue((path.parent / link).exists(), link)
            rows = re.findall(r"^engine/lereels publish (.*)$", text, re.M)
            self.assertEqual(len(rows), 13)
            for row in rows:
                publish._arguments(row.split())
            rehearsals = [row for row in rows if row.startswith("../my.reel/proof.mp4 ")]
            locale = " --lang zh" if path.parent.name == "zh-TW" else ""
            self.assertEqual(rehearsals, [f"../my.reel/proof.mp4 --platform {site} --rehearse{locale}"
                                          for site in ("instagram", "threads", "youtube")])
            commands.append([row.removesuffix(locale) if row in rehearsals else row for row in rows])
        self.assertEqual(*commands)

    def test_offline_ready_exit_and_mandarin_prompts(self):
        self.inspect.return_value = "Use --prepare NEW.mp4 before posting."
        self.assertEqual(self.command("instagram", "--require-ready", "--rehearse"), 3)
        self.input.assert_not_called()
        self.assertEqual(self.command("threads", "--require-ready", "--live"), 2)
        self.inspect.return_value = "29 s"
        for key, settings in [("youtube", ["課程", "/end", "", "/end", "", "否", "是"]),
                              ("instagram", ["咖啡", "/end", "否", "是"]), ("threads", ["☕️", "/end", "否"])]:
            self.assertEqual(self.command(key, "--lang", "zh", file=False), 0)
            self.input.side_effect = settings
            self.assertEqual(self.command(key, "--require-ready", "--rehearse", "--lang", "zh"), 0)
        self.assertIn("未登入", self.out.getvalue())
        self.assertIn("觀看權限　私人", self.out.getvalue())
        self.assertIn("AI 揭露　否", self.out.getvalue())
        self.hidden.assert_not_called()
        self.no_send()

    def test_precommit_check_flags_common_credentials_without_showing_them(self):
        guard = runpy.run_path(str(ROOT / ".github/check_paths.py"))["PRIVATE_VALUE"]
        for prefix in (b"IGAA", b"THAA", b"ya29.", b"authorization: Bearer ", b'"client_secret": "',
                       b"refresh_token=", b"?X-Amz-Signature=", b"&sig="):
            self.assertIsNotNone(guard.search(prefix + b"x" * 24))
        self.assertIsNone(guard.search(b"See the authorization guide for the token type."))


REAL_INPUT = input
REAL_TERMINAL = publish._terminal
