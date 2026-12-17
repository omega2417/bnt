"""TRU-OT Update Guard — research prototype of the transactional update agent.

Implements the eight controls as independent switches so that every
ablation in the finite model has an executable counterpart.

NOT production code.
"""

from truot.prototype.crypto import Signer, sha256_hex, canonicalize, verify_signature
from truot.prototype.storage import Store, init_site
from truot.prototype.detector import GOOD_WEIGHTS, BLIND_WEIGHTS, competent, telemetry
from truot.prototype.journal import append_journal, chain_ok
from truot.prototype.agent import update, recover, reboot, Reject
from truot.prototype.observer import observe, check_invariants

CONTROLS = ("sig", "ver", "snap", "atom", "mon", "emg", "mem", "jrn")

CONTROL_NAMES = {
    "sig": "Signature check",
    "ver": "Predeployment verification",
    "snap": "Immutable snapshot",
    "atom": "Atomic switch",
    "mon": "Postdeployment monitor",
    "emg": "Emergency model",
    "mem": "Deferred memory commit",
    "jrn": "Append-only journal",
}

__all__ = [
    "CONTROLS",
    "CONTROL_NAMES",
    "Signer",
    "Store",
    "init_site",
    "update",
    "recover",
    "reboot",
    "Reject",
    "observe",
    "check_invariants",
    "competent",
    "GOOD_WEIGHTS",
    "BLIND_WEIGHTS",
]
