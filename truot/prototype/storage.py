"""Durable file primitives and artifact store for the TRU-OT prototype."""

from __future__ import annotations

import os
from pathlib import Path

from truot.prototype.crypto import (
    Signer,
    canonicalize,
    make_bundle,
    sha256_hex,
)
from truot.prototype.detector import GOOD_WEIGHTS


def fsync_dir(directory: str | Path) -> None:
    fd = os.open(str(directory), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_durable(path: str | Path, data: bytes) -> None:
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        mv = memoryview(data)
        while mv:
            mv = mv[os.write(fd, mv):]
        os.fsync(fd)
    finally:
        os.close(fd)


def replace_durable(path: str | Path, data: bytes) -> None:
    path = str(path)
    tmp = path + ".tmp"
    write_durable(tmp, data)
    os.replace(tmp, path)
    fsync_dir(os.path.dirname(path))


def read_file(path: str | Path) -> bytes:
    with open(path, "rb") as f:
        return f.read()


class Store:
    """Content-addressed artifact store on a local filesystem."""

    def __init__(self, root: str | Path) -> None:
        self.root = str(root)

    def path(self, *parts: str) -> str:
        return os.path.join(self.root, *parts)

    def put(self, domain: str, vid: str, raw: bytes, sig: bytes) -> None:
        d = self.path(domain, vid)
        os.makedirs(d, exist_ok=True)
        write_durable(os.path.join(d, "bundle"), raw)
        write_durable(os.path.join(d, "sig"), sig)
        fsync_dir(d)

    def get(self, domain: str, vid: str) -> tuple[bytes, bytes]:
        return (
            read_file(self.path(domain, vid, "bundle")),
            read_file(self.path(domain, vid, "sig")),
        )


def init_site(root: str | Path, pub: bytes, signer: Signer) -> Store:
    st = Store(root)
    for d in ("versions", "snapshot", "emergency", "runtime"):
        os.makedirs(st.path(d))
    write_durable(st.path("pub"), pub)

    mem = [{"id": 0, "origin": "approved"}]
    raw, sig = make_bundle("v1", GOOD_WEIGHTS, mem, signer)
    st.put("versions", "v1", raw, sig)

    eraw, esig = make_bundle("emergency", GOOD_WEIGHTS, mem, signer)
    st.put("emergency", "em", eraw, esig)

    write_durable(st.path("memory"), canonicalize(mem))

    ptr = {
        "dom": "versions",
        "vid": "v1",
        "role": "trusted",
        "digest": sha256_hex(raw),
        "marker": "stable",
        "gates": [],
    }
    replace_durable(st.path("active"), canonicalize(ptr))
    write_durable(st.path("journal"), b"")
    return st
