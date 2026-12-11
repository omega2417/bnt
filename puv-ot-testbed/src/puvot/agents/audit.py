"""Audit agent: reconciles hashes, manifests, source lineage, scoring overlap.

CAN: reconcile hashes, manifests, source overlap, intersection with scoring
CANNOT: modify logs; can only flag violations
"""
import json
from pathlib import Path
from typing import Any

from puvot.crypto import generate_keypair
from puvot.ledger import Ledger


class AuditAgent:
    def __init__(self, output_dir: Path, session_id: int):
        self.session_id = session_id
        self._private_key, self._public_key = generate_keypair()
        self.ledger = Ledger(
            str(output_dir / f"audit_{session_id}.jsonl"),
            agent_name="audit",
            private_key=self._private_key,
        )
        self.violations: list[dict] = []

    def verify_hash_chain(self, log_path: Path) -> dict:
        """Verify that an append-only log has a valid hash chain."""
        check_ledger = Ledger(str(log_path), agent_name="audit_check")
        valid, count = check_ledger.verify_chain()
        result = {
            "event": "hash_chain_verified",
            "log_path": str(log_path),
            "valid": valid,
            "record_count": count,
        }
        self.ledger.append(result)
        if not valid:
            self.violations.append({"type": "hash_chain_broken", "log": str(log_path)})
        return result

    def check_source_overlap(self, scoring_ids: set[int],
                             training_ids: set[int],
                             audit_ids: set[int],
                             sentinel_ids: set[int]) -> dict:
        """Check that sealed scoring cases don't overlap with other sets."""
        overlap_training = scoring_ids & training_ids
        overlap_audit = scoring_ids & audit_ids
        overlap_sentinel = scoring_ids & sentinel_ids

        result = {
            "event": "source_overlap_check",
            "scoring_vs_training": len(overlap_training),
            "scoring_vs_audit": len(overlap_audit),
            "scoring_vs_sentinel": len(overlap_sentinel),
            "clean": len(overlap_training) == 0 and len(overlap_audit) == 0 and len(overlap_sentinel) == 0,
        }
        self.ledger.append(result)
        if not result["clean"]:
            self.violations.append({
                "type": "source_overlap",
                "details": result,
            })
        return result

    def verify_manifest(self, manifest: dict, policy_hash: str) -> dict:
        """Verify manifest consistency."""
        policy_match = manifest.get("policy_hash") == policy_hash
        result = {
            "event": "manifest_verified",
            "policy_hash_match": policy_match,
            "session_id": manifest.get("session_id"),
        }
        self.ledger.append(result)
        if not policy_match:
            self.violations.append({"type": "policy_hash_mismatch"})
        return result

    def check_prebranch_identity(self, arm_decisions: dict[str, list[dict]],
                                 identity_end: int = 29) -> dict:
        """Verify identical decisions across arms in pre-branch batches."""
        mismatches = []
        for batch_id in range(identity_end + 1):
            hashes = {}
            for arm, decisions in arm_decisions.items():
                if batch_id < len(decisions):
                    h = decisions[batch_id].get("predictions_hash", "")
                    hashes[arm] = h
            if len(set(hashes.values())) > 1:
                mismatches.append({"batch_id": batch_id, "hashes": hashes})

        result = {
            "event": "prebranch_identity_check",
            "mismatches": len(mismatches),
            "details": mismatches[:5],
        }
        self.ledger.append(result)
        if mismatches:
            self.violations.append({"type": "prebranch_mismatch", "count": len(mismatches)})
        return result

    def get_violations(self) -> list[dict]:
        return self.violations
