"""Deterministic seed derivation: seed = H(session, replicate, batch, purpose)."""
import hashlib


def derive_seed(session: int, replicate: int, batch: int, purpose: str) -> int:
    tag = f"{session}:{replicate}:{batch}:{purpose}"
    h = hashlib.sha256(tag.encode()).digest()
    return int.from_bytes(h[:4], "big")
