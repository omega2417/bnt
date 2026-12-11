"""Delivery agent: delivers signed records between Site A and Site B.

CAN: deliver signed records (primary or alternate queue), count duplicates
CANNOT: modify record contents
"""
from dataclasses import dataclass, field
from pathlib import Path

from puvot.crypto import generate_keypair, verify_signature, Ed25519PublicKey
from puvot.ledger import Ledger


@dataclass
class DeliveryRecord:
    batch_id: int
    payload: dict
    signature: bytes
    queue: str = "primary"
    duplicate_count: int = 0


class DeliveryAgent:
    def __init__(self, output_dir: Path, session_id: int):
        self.session_id = session_id
        self._private_key, self._public_key = generate_keypair()
        self.ledger = Ledger(
            str(output_dir / f"delivery_{session_id}.jsonl"),
            agent_name="delivery",
            private_key=self._private_key,
        )
        self._delivered: set[str] = set()

    def deliver(self, record: DeliveryRecord,
                sender_pubkey: Ed25519PublicKey | None = None) -> dict:
        """Deliver a signed record. Check signature if sender key provided."""
        record_id = f"{record.batch_id}:{record.queue}"

        if sender_pubkey is not None:
            valid = verify_signature(sender_pubkey, str(record.payload).encode(),
                                     record.signature)
            if not valid:
                self.ledger.append({
                    "event": "delivery_rejected",
                    "batch_id": record.batch_id,
                    "reason": "invalid_signature",
                })
                return {"status": "rejected", "reason": "invalid_signature"}

        is_duplicate = record_id in self._delivered
        if is_duplicate:
            record.duplicate_count += 1

        self._delivered.add(record_id)
        self.ledger.append({
            "event": "delivery_completed",
            "batch_id": record.batch_id,
            "queue": record.queue,
            "is_duplicate": is_duplicate,
            "duplicate_count": record.duplicate_count,
        })
        return {"status": "delivered", "is_duplicate": is_duplicate,
                "duplicate_count": record.duplicate_count}
