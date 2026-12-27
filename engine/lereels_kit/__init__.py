# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Local editing engine for LeReels Content Skills."""

__version__ = "0.4.0"


class Problem(Exception):
    """Something the person, or the AI working for them, can fix. The message says how."""
