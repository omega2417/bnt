"""Append-only, hash-chained journal for the TRU-OT prototype."""

from __future__ import annotations

import json
import os
from typing import Any

from truot.prototype.crypto import canonicalize, sha256_hex
from truot.prototype.storage import Store, read_file


def append_journal(
    st: Store,
    controls: frozenset[str],
    event: str,
    **kwargs: Any,
) -> None:
    if "jrn" not in controls:
        return
    raw = read_file(st.path("journal"))
    lines = raw.strip().split(b"\n")
    prev = lines[-1] if raw.strip() else b""
    record = canonicalize({"ev": event, "prev": sha256_hex(prev), **kwargs}) + b"\n"
    fd = os.open(st.path("journal"), os.O_WRONLY | os.O_APPEND)
    try:
        os.write(fd, record)
        os.fsync(fd)
    finally:
        os.close(fd)


def chain_ok(st: Store) -> bool:
    raw = read_file(st.path("journal"))
    prev = b""
    for line in raw.strip().split(b"\n"):
        if not line:
            continue
        record = json.loads(line)
        if record["prev"] != sha256_hex(prev):
            return False
        prev = line
    return True
