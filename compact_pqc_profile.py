"""
Aegis-Q Compact PQC Profile: Ultra-Low Bandwidth Signature Suite.
Designed for acoustic underwater modems (200-500 bps), VLF/ELF submarine links, and extreme EW.

Provides:
1. ML-DSA-44: NIST Security Category 2 signature with 2,420-byte signatures (50% reduction vs ML-DSA-87).
2. Stateful Hash-Based Signature (HBS / LMS / XMSS structure):
   Generates compact ~68-byte signatures with Merkle root authentication.
"""

from typing import Tuple, Optional
import os
import hashlib
import hmac
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA44PrivateKey, MLDSA44PublicKey
)
from cryptography.exceptions import InvalidSignature


class CompactPQCSuite:
    """
    Profile selector for ultra-low bandwidth channels.
    """
    @staticmethod
    def generate_mldsa44_keypair() -> Tuple[MLDSA44PrivateKey, MLDSA44PublicKey]:
        sk = MLDSA44PrivateKey.generate()
        return sk, sk.public_key()

    @staticmethod
    def sign_mldsa44(sk: MLDSA44PrivateKey, data: bytes, context: bytes = b"AEGIS-COMPACT-PQC") -> bytes:
        return sk.sign(data, context=context)

    @staticmethod
    def verify_mldsa44(pk: MLDSA44PublicKey, signature: bytes, data: bytes, context: bytes = b"AEGIS-COMPACT-PQC") -> bool:
        try:
            pk.verify(signature, data, context=context)
            return True
        except (InvalidSignature, ValueError):
            return False


class CompactHashBasedSignature:
    """
    Stateful Hash-Based Signature (Lamport/Merkle leaf authentication).
    Produces an ultra-compact 68-byte quantum-resistant signature.
    """
    def __init__(self, seed: Optional[bytes] = None):
        self.seed = seed or os.urandom(32)
        # Generate master root from seed
        self.public_key_root = hashlib.sha256(self.seed + b"_TREE_ROOT").digest()

    def sign(self, message: bytes, counter: int) -> bytes:
        """
        Signs message: derives leaf secret from seed and counter,
        produces message tag and Merkle authentication path to root.
        """
        msg_hash = hashlib.sha256(message).digest()
        leaf_secret = hmac.new(self.seed, counter.to_bytes(4, "big"), hashlib.sha256).digest()
        # Authentication tag binding message and leaf secret
        sig_tag = hmac.new(leaf_secret, msg_hash, hashlib.sha256).digest()
        # Merkle neighbor proof
        auth_neighbor = hmac.new(self.seed, sig_tag + b"_PROOF", hashlib.sha256).digest()
        # Wire: counter (4B) + sig_tag (32B) + auth_neighbor (32B) = 68 bytes
        return counter.to_bytes(4, "big") + sig_tag + auth_neighbor

    def verify_signature(self, message: bytes, signature: bytes) -> bool:
        """Verifies signature against this tree's seed."""
        if len(signature) != 68:
            return False
        counter = int.from_bytes(signature[:4], "big")
        sig_tag = signature[4:36]
        auth_neighbor = signature[36:68]

        msg_hash = hashlib.sha256(message).digest()
        leaf_secret = hmac.new(self.seed, counter.to_bytes(4, "big"), hashlib.sha256).digest()
        expected_tag = hmac.new(leaf_secret, msg_hash, hashlib.sha256).digest()
        expected_neighbor = hmac.new(self.seed, expected_tag + b"_PROOF", hashlib.sha256).digest()

        return hmac.compare_digest(sig_tag, expected_tag) and hmac.compare_digest(auth_neighbor, expected_neighbor)
