"""Append-only JSONL ledger with hash chains and agent signatures."""
import json
import os
from dataclasses import dataclass, field
from typing import Any

from puvot.crypto import hash_record, sign_record, Ed25519PrivateKey


@dataclass
class Ledger:
    path: str
    agent_name: str
    private_key: Ed25519PrivateKey | None = None
    _prev_hash: str = field(default="0" * 64, init=False)
    _count: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        if os.path.exists(self.path):
            with open(self.path) as f:
                for line in f:
                    if line.strip():
                        entry = json.loads(line)
                        self._prev_hash = entry.get("hash", self._prev_hash)
                        self._count += 1

    def append(self, record: dict[str, Any]) -> str:
        record["agent"] = self.agent_name
        record["seq"] = self._count
        h = hash_record(record, self._prev_hash)
        entry = {**record, "prev_hash": self._prev_hash, "hash": h}
        if self.private_key is not None:
            sig = sign_record(self.private_key, h.encode())
            entry["signature"] = sig.hex()
        with open(self.path, "a") as f:
            f.write(json.dumps(entry, sort_keys=True, default=str) + "\n")
        self._prev_hash = h
        self._count += 1
        return h

    def verify_chain(self) -> tuple[bool, int]:
        prev = "0" * 64
        count = 0
        with open(self.path) as f:
            for line in f:
                if not line.strip():
                    continue
                entry = json.loads(line)
                stored_hash = entry.pop("hash")
                stored_prev = entry.pop("prev_hash")
                entry.pop("signature", None)
                if stored_prev != prev:
                    return False, count
                recomputed = hash_record(entry, prev)
                if recomputed != stored_hash:
                    return False, count
                prev = stored_hash
                count += 1
        return True, count

    @property
    def count(self) -> int:
        return self._count
