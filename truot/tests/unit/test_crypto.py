"""Tests for cryptographic primitives."""
from truot.prototype.crypto import Signer, sha256_hex, canonicalize, verify_signature


class TestCrypto:
    def test_signer_creation(self):
        s = Signer()
        assert len(s.public_bytes) == 32

    def test_sign_verify(self):
        s = Signer()
        data = b"test data"
        sig = s.sign(data)
        assert verify_signature(data, sig, s.public_bytes)

    def test_verify_wrong_key(self):
        s1, s2 = Signer(), Signer()
        data = b"test data"
        sig = s1.sign(data)
        assert not verify_signature(data, sig, s2.public_bytes)

    def test_canonicalize_deterministic(self):
        d1 = {"b": 2, "a": 1}
        d2 = {"a": 1, "b": 2}
        assert canonicalize(d1) == canonicalize(d2)

    def test_digest_consistency(self):
        data = b"hello world"
        assert sha256_hex(data) == sha256_hex(data)
        assert sha256_hex(data) != sha256_hex(b"hello worl")
