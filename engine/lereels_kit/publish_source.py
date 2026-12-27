# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Compare a user-approved HTTPS object with the reviewed MP4. Never send provider credentials."""

import hashlib
import ipaddress
import socket
import ssl
import time
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlsplit

from . import Problem, publish_meta

_UNAVAILABLE = "Cannot read the complete video. Check link expiry, access and network, or use the app."
_MISMATCH = "The remote file differs from the reviewed MP4. Stop and check the exact export."


def _destination(host):
    answers = socket.getaddrinfo(host + ".", 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    if not answers:
        raise Problem(_UNAVAILABLE)
    for family, _, _, _, address in answers:
        ip = ipaddress.ip_address(address[0])
        if (family not in (socket.AF_INET, socket.AF_INET6) or not ip.is_global or ip.is_multicast
                or ip.is_reserved or ip.is_loopback or ip.is_link_local
                or (ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip.is_site_local
                                         or ip not in ipaddress.ip_network("2000::/3")))):
            raise Problem("Use a public HTTPS video host with only public network addresses.")
    family, _, _, _, address = answers[0]
    return family, address


class _Direct(HTTPSConnection):
    """Connect to a checked address exactly once. Preserve the hostname for TLS and Host."""

    def connect(self):
        family, address = _destination(self.host)
        with socket.socket(family, socket.SOCK_STREAM) as raw:
            raw.settimeout(self.timeout)
            raw.connect(address)
            self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=self.host)


def verify(url: str, size: int, signature: str):
    parts = urlsplit(publish_meta.validate_url(url))
    target = (parts.path or "/") + ("?" + parts.query if parts.query else "")
    deadline = time.monotonic() + 180
    try:
        with closing(_Direct(parts.hostname, timeout=15)) as conn:
            conn.set_debuglevel(0)
            conn.request("GET", target, headers={"Accept-Encoding": "identity", "Connection": "close"})
            with closing(conn.getresponse()) as response:
                if response.status != 200 or response.getheader("Content-Encoding", "identity") != "identity":
                    raise Problem(_UNAVAILABLE)
                length = response.getheader("Content-Length")
                if length is not None and (length != str(size) or response.getheader("Transfer-Encoding")):
                    raise Problem(_MISMATCH)
                digest, count = hashlib.sha256(), 0
                while count <= size:
                    chunk = response.read1(min(131072, size + 1 - count))
                    if time.monotonic() >= deadline:
                        raise Problem(_UNAVAILABLE)
                    if not chunk:
                        break
                    digest.update(chunk)
                    count += len(chunk)
                if count != size or digest.hexdigest() != signature:
                    raise Problem(_MISMATCH)
    except (OSError, ValueError, HTTPException, UnicodeError):
        raise Problem(_UNAVAILABLE) from None
