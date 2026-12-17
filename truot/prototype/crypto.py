"""Cryptographic primitives: Ed25519 signing, SHA-256 digests, canonical serialization."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonicalize(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


@dataclass
class Signer:
    """Ed25519 key pair for artifact signing."""

    _private_key: Ed25519PrivateKey = field(default_factory=Ed25519PrivateKey.generate)

    @property
    def public_bytes(self) -> bytes:
        return self._private_key.public_key().public_bytes_raw()

    def sign(self, data: bytes) -> bytes:
        return self._private_key.sign(sha256_hex(data).encode())


def verify_signature(raw: bytes, sig: bytes, pub: bytes) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(pub).verify(sig, sha256_hex(raw).encode())
        return True
    except InvalidSignature:
        return False


def make_bundle(
    name: str,
    weights: dict,
    memory: list[dict],
    signer: Signer | None,
    pad: int = 0,
) -> tuple[bytes, bytes]:
    body = {"name": name, "weights": weights, "memory": memory}
    if pad > 0:
        body["pad"] = "0" * pad
    raw = canonicalize(body)
    sig = signer.sign(raw) if signer else b"\0" * 64
    return raw, sig
