"""Verification agent (Site B): answers 24 audit-ID requests, signs replies.

CAN: answer 24 audit-ID requests, sign each reply (Ed25519)
CANNOT: see arm, model or predictions
"""
from pathlib import Path

from puvot.crypto import generate_keypair, sign_record, public_key_bytes
from puvot.ledger import Ledger


class VerificationAgent:
    def __init__(self, output_dir: Path, session_id: int):
        self.session_id = session_id
        self._private_key, self._public_key = generate_keypair()
        self.ledger = Ledger(
            str(output_dir / f"verification_{session_id}.jsonl"),
            agent_name="verification",
            private_key=self._private_key,
        )

    def answer_audit(self, batch_id: int, request_ids: list[int],
                     true_labels: dict[int, int],
                     withhold: bool = False) -> dict:
        """Provide verified labels for the requested IDs."""
        if withhold:
            self.ledger.append({
                "event": "audit_withheld",
                "batch_id": batch_id,
                "reason": "verification_interrupted",
            })
            return {"status": "expired", "n_verified": 0, "batch_id": batch_id}

        verified = {}
        for rid in request_ids:
            if rid in true_labels:
                verified[rid] = true_labels[rid]

        payload = {
            "event": "audit_response",
            "batch_id": batch_id,
            "n_requested": len(request_ids),
            "n_verified": len(verified),
            "verified_ids": list(verified.keys()),
        }
        sig = sign_record(self._private_key, str(payload).encode())
        payload["signature"] = sig.hex()

        self.ledger.append(payload)
        return {"status": "ok", "n_verified": len(verified),
                "verified_labels": verified, "batch_id": batch_id}

    @property
    def public_key(self) -> bytes:
        return public_key_bytes(self._public_key)
