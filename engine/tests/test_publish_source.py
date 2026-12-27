# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Offline verification of a reviewed video and duplicate protection across sessions."""

import hashlib
import io
import socket
import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from lereels_kit import Problem
from lereels_kit import publish_history as history
from lereels_kit import publish_source as source

HOST = "cdn.example.org"
VIDEO = f"https://{HOST}/approved.mp4?expires=60&signature=fixture-only"
DATA = b"reviewed video bytes"
SIGNATURE = hashlib.sha256(DATA).hexdigest()


def address(ip):
    family = socket.AF_INET6 if ":" in ip else socket.AF_INET
    endpoint = (ip, 443, 0, 0) if family == socket.AF_INET6 else (ip, 443)
    return family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", endpoint


class Source(unittest.TestCase):
    def setUp(self):
        # Even the tests that exercise the HTTP client use an in-memory wire only.
        self.dns = self.enterContext(patch.object(socket, "getaddrinfo", return_value=[address("93.184.216.34")]))
        self.enterContext(patch.object(socket, "create_connection", side_effect=AssertionError("unexpected network")))
        self.socket = self.enterContext(patch.object(socket, "socket"))
        self.raw = self.socket.return_value.__enter__.return_value
        self.context = self.enterContext(patch.object(ssl, "create_default_context"))
        self.wrap = self.context.return_value.wrap_socket
        self.wire = self.wrap.return_value
        self.wire.makefile.return_value = io.BytesIO(b"HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n" + DATA)

    def test_exact_bytes_from_a_checked_address_preserve_hostname_and_isolate_credentials(self):
        source.verify(VIDEO, len(DATA), SIGNATURE)
        self.dns.assert_called_once_with(HOST + ".", 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
        self.socket.assert_called_once_with(socket.AF_INET, socket.SOCK_STREAM)
        self.raw.connect.assert_called_once_with(("93.184.216.34", 443))
        self.raw.settimeout.assert_called_once_with(15)
        self.context.assert_called_once_with()
        self.wrap.assert_called_once_with(self.raw, server_hostname=HOST)
        request = b"".join(c.args[0] for c in self.wire.sendall.call_args_list).decode("ascii")
        line, *headers = request.strip().split("\r\n")
        self.assertEqual(line, "GET /approved.mp4?expires=60&signature=fixture-only HTTP/1.1")
        self.assertCountEqual(headers, ["Host: " + HOST, "Accept-Encoding: identity", "Connection: close"])
        self.assertNotIn("Authorization", request)
        self.assertNotIn("Cookie", request)

    def test_mixed_answers_are_rejected_before_connection_in_either_order(self):
        public = address("93.184.216.34")
        for ip in ("127.0.0.1", "192.168.4.20", "169.254.1.1", "::1", "fe80::1", "fd00::7", "::ffff:127.0.0.1"):
            for answers in ([public, address(ip)], [address(ip), public]):
                with self.subTest(ip=ip, first=answers[0][-1]), self.assertRaises(Problem):
                    self.dns.return_value = answers
                    source.verify(VIDEO, len(DATA), SIGNATURE)
        self.socket.assert_not_called()
        self.wrap.assert_not_called()

    def test_resolution_and_tls_failures_never_send_a_request_or_echo_the_private_link(self):
        for failure in (socket.gaierror(VIDEO), [], [address("93.184.216.34")]):
            self.dns.side_effect = [failure]
            self.wrap.side_effect = ssl.SSLCertVerificationError(VIDEO)
            with self.assertRaises(Problem) as seen:
                source.verify(VIDEO, len(DATA), SIGNATURE)
            self.assertNotIn("fixture-only", str(seen.exception))
        self.wrap.assert_called_once()
        self.wire.sendall.assert_not_called()

    def reply(self, body=DATA, status=200, **headers):
        conn = self.enterContext(patch.object(source, "_Direct")).return_value
        response = conn.getresponse.return_value
        response.status = status
        response.getheader.side_effect = headers.get
        response.read1.side_effect = io.BytesIO(body).read1
        return conn, response

    def test_equal_length_substitution_truncation_and_an_extra_byte_fail_closed(self):
        for body in (DATA[::-1], DATA[:-1], DATA + b"x"):
            with self.subTest(size=len(body)):
                conn, response = self.reply(body)
                with self.assertRaisesRegex(Problem, "differs"):
                    source.verify(VIDEO, len(DATA), SIGNATURE)
                conn.close.assert_called_once()
                response.close.assert_called_once()

    def test_length_and_encoding_are_checked_before_reading_any_bytes(self):
        for headers in [
            {"Content-Length": str(len(DATA) - 1)}, {"Content-Length": str(len(DATA) + 1)},
            {"Content-Length": str(len(DATA)), "Transfer-Encoding": "chunked"}, {"Content-Encoding": "gzip"},
        ]:
            with self.subTest(headers=headers):
                _, response = self.reply(**headers)
                with self.assertRaises(Problem):
                    source.verify(VIDEO, len(DATA), SIGNATURE)
                response.read1.assert_not_called()

    def test_redirect_denial_expiry_and_partial_responses_are_not_followed_or_read(self):
        for code in (301, 302, 307, 308, 403, 410, 206):
            with self.subTest(code=code):
                conn, response = self.reply(status=code, Location=VIDEO)
                with self.assertRaises(Problem) as seen:
                    source.verify(VIDEO, len(DATA), SIGNATURE)
                self.assertNotIn("fixture-only", str(seen.exception))
                self.assertEqual(conn.request.call_count, 1)
                response.read1.assert_not_called()
                response.close.assert_called_once()

    def test_reads_use_bounded_blocks_and_stop_at_one_excess_byte(self):
        data = bytes(131072 + 12)
        for extra in (b"", bytes(1_000_000)):
            with self.subTest(extra=len(extra)):
                _, response = self.reply(data + extra)
                expected = hashlib.sha256(data).hexdigest()
                if extra:
                    with self.assertRaises(Problem):
                        source.verify(VIDEO, len(data), expected)
                else:
                    source.verify(VIDEO, len(data), expected)
                self.assertEqual(response.read1.call_args_list, [call(131072), call(13)] + ([] if extra else [call(1)]))

    def test_read_timeout_and_elapsed_deadline_do_not_retry(self):
        for failure in (TimeoutError(VIDEO), DATA):
            with self.subTest(failure=failure), patch.object(source.time, "monotonic", side_effect=[0, 181]):
                conn, response = self.reply(**{"Content-Length": str(len(DATA))})
                response.read1.side_effect = [failure]
                with self.assertRaises(Problem) as seen:
                    source.verify(VIDEO, len(DATA), SIGNATURE)
                self.assertNotIn("fixture-only", str(seen.exception))
                response.read1.assert_called_once()
                conn.close.assert_called_once()


class SendHistory(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(history.media, "home", return_value=root))
        self.folder = root / "publishing"
        self.platform, self.account = "instagram", "fixture-account-id"
        self.key = SIGNATURE, self.platform, self.account
        self.tag = hashlib.sha256(f"{self.platform}/{self.account}".encode()).hexdigest()[:20]
        self.path = self.folder / f"{SIGNATURE}.{self.platform}.{self.tag}"

    def states(self):
        return history.status(SIGNATURE, self.platform)

    def test_parallel_sessions_cannot_send_or_resolve_while_the_first_holds_the_lock(self):
        with history.record(*self.key):
            self.assertEqual(self.states(), [(self.tag, "unknown")])
            # Independent opens get separate file descriptions, even in one process.
            for resolving in (False, True):
                with self.assertRaisesRegex(Problem, "busy"), history.record(*self.key, resolving=resolving):
                    self.fail("a concurrent writer acquired the record")
        self.assertEqual(self.states(), [(self.tag, "accepted")])
        for resolving in (False, True):
            with self.assertRaises(Problem), history.record(*self.key, resolving=resolving):
                self.fail("an accepted submission was reopened")

    def test_only_hashes_platform_and_result_persist_and_destinations_are_independent(self):
        self.assertEqual(self.states(), [])
        with history.record(*self.key):
            pass
        self.assertEqual(list(self.folder.iterdir()), [self.path])
        self.assertEqual(self.path.read_bytes(), b"accepted")
        self.assertFalse(self.folder.stat().st_mode & 0o077)
        self.assertFalse(self.path.stat().st_mode & 0o077)
        self.assertNotIn(self.account, self.path.name)
        self.assertEqual(history.status(SIGNATURE, "threads"), [])
        with history.record(SIGNATURE, "threads", self.account), history.record(SIGNATURE, self.platform, "second"):
            pass
        self.assertEqual(len(self.states()), 2)
        self.assertNotEqual(history.status(SIGNATURE, "threads")[0][0], self.tag)

    def test_interruption_blocks_retry_until_manual_reconciliation(self):
        with self.assertRaises(KeyboardInterrupt), history.record(*self.key):
            raise KeyboardInterrupt
        with history.record(*self.key, resolving=True):
            pass  # User cancelled reconciliation.
        self.assertEqual(self.states(), [(self.tag, "unknown")])
        with self.assertRaisesRegex(Problem, "unknown"), history.record(*self.key):
            self.fail("automatic retry")
        with history.record(*self.key, resolving=True) as update:
            update(False)
        self.assertEqual(self.states(), [(self.tag, "cleared")])
        with self.assertRaises(TimeoutError), history.record(*self.key):
            raise TimeoutError(VIDEO)
        self.assertEqual(self.path.read_bytes(), b"unknown")
        with history.record(*self.key, resolving=True) as update:
            update(True)
        self.assertEqual(self.states(), [(self.tag, "accepted")])

    def test_missing_and_incomplete_records_cannot_silently_count_as_clearance(self):
        with self.assertRaises(Problem), history.record(*self.key, resolving=True):
            self.fail("no submission to resolve")
        for data in (b"", b"acce", b"accepted followed by another state"):
            with self.subTest(data=data):
                self.path.write_bytes(data)
                self.path.chmod(0o600)
                self.assertEqual(self.states(), [(self.tag, "unknown")])
                with self.assertRaises(Problem), history.record(*self.key):
                    self.fail("incomplete record permitted another send")

    def test_failed_sync_never_reaches_submission_or_enables_an_automatic_retry(self):
        with patch.object(history.os, "fsync", side_effect=OSError("disk unavailable")):
            with self.assertRaises(OSError), history.record(*self.key):
                self.fail("submission started before durable storage")
        self.assertEqual(self.states(), [(self.tag, "unknown")])
        with self.assertRaises(Problem), history.record(*self.key):
            self.fail("ambiguous record permitted another send")

    def test_unsafe_history_folder_and_linked_or_public_records_fail_closed(self):
        self.folder.mkdir(mode=0o700)
        self.folder.chmod(0o755)
        with self.assertRaises(Problem):
            self.states()
        self.folder.chmod(0o700)
        other = self.folder / "other"
        other.write_bytes(b"cleared")
        other.chmod(0o600)
        self.path.symlink_to(other)
        with self.assertRaises(Problem):
            self.states()
        with self.assertRaises((Problem, OSError)), history.record(*self.key):
            self.fail("linked record opened for writing")
        self.path.unlink()
        self.path.hardlink_to(other)
        with self.assertRaises(Problem):
            self.states()
        with self.assertRaises(Problem), history.record(*self.key):
            self.fail("multiply linked record opened for writing")
        self.path.unlink()
        other.rename(self.path)
        self.path.chmod(0o644)
        with self.assertRaises(Problem):
            self.states()
        with self.assertRaises(Problem), history.record(*self.key):
            self.fail("insecure permissions accepted")
        self.assertEqual(self.path.read_bytes(), b"cleared")
