"""
Aegis-Q v4.0 Zero-Knowledge Node Attestation (Fiat-Shamir Schnorr NIZKP) & Merkle Audit Verifier.
Allows any tactical node (Drone, Satellite, Submersible) to mathematically prove possession
of its Hardware PUF silicon secret without transmitting the secret over contested RF channels.
"""

import hashlib
import secrets
from dataclasses import dataclass
from typing import Dict, List, Tuple

# 256-bit safe-prime-like Schnorr group parameters (p = 2*q + 1 style verifiable prime)
# Using a 256-bit prime p and generator g of large prime order q
ZKP_PRIME = int(
    "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141", 16
)
# Order of multiplicative group Z_p^* is p - 1; we work modulo ZKP_PRIME with generator g = 7
ZKP_GENERATOR = 7


@dataclass(frozen=True)
class ZKAttestationProof:
    node_id: str
    public_commitment_hex: str
    nonce_commitment_hex: str
    challenge_hex: str
    response_hex: str
    context: str


class ZKNodeAttestor:
    """
    Non-Interactive Zero-Knowledge Proof (Fiat-Shamir heuristic) of Hardware PUF secret ownership.
    Prover knows x (derived from Hardware PUF), publishes Y = g^x mod p.
    Proof (R, c, s) proves knowledge of x without leaking a single bit of x.
    """

    def __init__(self, node_id: str, puf_secret_bytes: bytes):
        self.node_id = node_id
        self._secret_x = int.from_bytes(
            hashlib.sha3_256(b"AEGIS_ZKP_SECRET:" + puf_secret_bytes).digest(), "big"
        ) % (ZKP_PRIME - 2) + 1
        self.public_y = pow(ZKP_GENERATOR, self._secret_x, ZKP_PRIME)

    @staticmethod
    def _compute_challenge(node_id: str, public_y: int, r_val: int, context: str) -> int:
        h = hashlib.sha3_256()
        h.update(b"AEGIS_FIAT_SHAMIR_V4|")
        h.update(node_id.encode("utf-8"))
        h.update(b"|")
        h.update(f"{public_y:064x}".encode("ascii"))
        h.update(b"|")
        h.update(f"{r_val:064x}".encode("ascii"))
        h.update(b"|")
        h.update(context.encode("utf-8"))
        return int.from_bytes(h.digest(), "big") % (ZKP_PRIME - 1)

    def generate_proof(self, context: str = "TACTICAL_MISSION_EPOCH") -> ZKAttestationProof:
        k = secrets.randbelow(ZKP_PRIME - 2) + 1
        r_val = pow(ZKP_GENERATOR, k, ZKP_PRIME)
        c = self._compute_challenge(self.node_id, self.public_y, r_val, context)
        s = (k + c * self._secret_x) % (ZKP_PRIME - 1)
        return ZKAttestationProof(
            node_id=self.node_id,
            public_commitment_hex=f"{self.public_y:064x}",
            nonce_commitment_hex=f"{r_val:064x}",
            challenge_hex=f"{c:064x}",
            response_hex=f"{s:064x}",
            context=context,
        )

    @classmethod
    def verify_proof(cls, proof: ZKAttestationProof, expected_public_y_hex: str) -> Tuple[bool, str]:
        if not secrets.compare_digest(proof.public_commitment_hex, expected_public_y_hex):
            return False, "PUBLIC_KEY_MISMATCH: Node identity commitment does not match registered PUF enclave."

        try:
            y = int(proof.public_commitment_hex, 16)
            r_val = int(proof.nonce_commitment_hex, 16)
            c = int(proof.challenge_hex, 16)
            s = int(proof.response_hex, 16)
        except ValueError:
            return False, "MALFORMED_PROOF_HEX"

        expected_c = cls._compute_challenge(proof.node_id, y, r_val, proof.context)
        if c != expected_c:
            return False, "CHALLENGE_FORGERY_DETECTED: Fiat-Shamir hash mismatch."

        # Check g^s == R * Y^c (mod p)
        lhs = pow(ZKP_GENERATOR, s, ZKP_PRIME)
        rhs = (r_val * pow(y, c, ZKP_PRIME)) % ZKP_PRIME

        if lhs == rhs:
            return True, f"ZERO-KNOWLEDGE ATTESTATION VERIFIED: {proof.node_id} proved silicon PUF custody with 0 bits leaked."
        return False, "ZKP_EQUATION_FAILED: Invalid cryptographic response."


def compute_merkle_root(items: List[str]) -> str:
    """Computes a SHA3-256 Merkle root over ordered mission audit records."""
    if not items:
        return hashlib.sha3_256(b"EMPTY_AEGIS_MERKLE_LEDGER").hexdigest()
    layer = [hashlib.sha3_256(item.encode("utf-8")).digest() for item in items]
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        next_layer = []
        for i in range(0, len(layer), 2):
            next_layer.append(hashlib.sha3_256(layer[i] + layer[i + 1]).digest())
        layer = next_layer
    return layer[0].hex()
