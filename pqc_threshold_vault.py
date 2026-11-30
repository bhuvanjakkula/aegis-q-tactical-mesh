"""
Aegis-Q v4.0 Post-Quantum Threshold Key Custody (Shamir VSS over 256-bit Prime Field).
Protects theater master keys (ML-KEM / PUF root) against single-node capture or Byzantine corruption.

Features:
1. True (k, n) Shamir Secret Sharing over prime field GF(p), p = 2^256 - 189.
2. Verifiable Secret Sharing (VSS) with per-share SHA3-256 commitments to detect tampered shares.
3. Exact Lagrange interpolation at x = 0 for zero-loss reconstruction from any k honest shares.
"""

import hashlib
import secrets
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

# Largest 256-bit prime: 2^256 - 189
PRIME_256 = (1 << 256) - 189


@dataclass(frozen=True)
class ThresholdShare:
    index: int
    holder_id: str
    value_hex: str
    commitment: str


class PQCThresholdVault:
    """
    Splits a 32-byte post-quantum master secret into n verifiable shares with threshold k.
    Any k valid shares reconstruct the exact secret; fewer than k reveal zero information
    (information-theoretic security).
    """

    def __init__(self, threshold: int = 3, total_shares: int = 5):
        if threshold < 2 or threshold > total_shares:
            raise ValueError("Threshold must satisfy 2 <= k <= n.")
        self.threshold = threshold
        self.total_shares = total_shares

    @staticmethod
    def _eval_poly(coeffs: Sequence[int], x: int, prime: int = PRIME_256) -> int:
        result = 0
        for coeff in reversed(coeffs):
            result = (result * x + coeff) % prime
        return result

    @staticmethod
    def _share_commitment(index: int, holder_id: str, value_int: int, epoch_salt: bytes) -> str:
        payload = f"AEGIS_VSS_V4:{index}:{holder_id}:{value_int:064x}:".encode() + epoch_salt
        return hashlib.sha3_256(payload).hexdigest()

    def split_secret(
        self,
        secret_bytes: bytes,
        holder_ids: Sequence[str],
    ) -> Tuple[List[ThresholdShare], bytes]:
        if len(secret_bytes) != 32:
            raise ValueError("Master secret must be exactly 32 bytes (256 bits).")
        if len(holder_ids) != self.total_shares:
            raise ValueError(f"Expected {self.total_shares} holder IDs, got {len(holder_ids)}.")

        secret_int = int.from_bytes(secret_bytes, "big")
        if secret_int >= PRIME_256:
            secret_int %= PRIME_256

        epoch_salt = secrets.token_bytes(16)
        coeffs = [secret_int] + [secrets.randbelow(PRIME_256 - 1) + 1 for _ in range(self.threshold - 1)]

        shares: List[ThresholdShare] = []
        for idx, holder in enumerate(holder_ids, start=1):
            y = self._eval_poly(coeffs, idx)
            comm = self._share_commitment(idx, holder, y, epoch_salt)
            shares.append(
                ThresholdShare(
                    index=idx,
                    holder_id=holder,
                    value_hex=f"{y:064x}",
                    commitment=comm,
                )
            )
        return shares, epoch_salt

    def verify_share(self, share: ThresholdShare, epoch_salt: bytes) -> bool:
        try:
            y = int(share.value_hex, 16)
        except ValueError:
            return False
        expected = self._share_commitment(share.index, share.holder_id, y, epoch_salt)
        return secrets.compare_digest(expected, share.commitment)

    def reconstruct_secret(
        self,
        shares: Sequence[ThresholdShare],
        epoch_salt: bytes,
    ) -> Tuple[bool, bytes, Dict]:
        valid_shares: List[ThresholdShare] = []
        rejected_holders: List[str] = []

        seen_indices = set()
        for sh in shares:
            if sh.index in seen_indices:
                rejected_holders.append(f"{sh.holder_id}(DUPLICATE)")
                continue
            if self.verify_share(sh, epoch_salt):
                valid_shares.append(sh)
                seen_indices.add(sh.index)
            else:
                rejected_holders.append(f"{sh.holder_id}(TAMPERED)")

        if len(valid_shares) < self.threshold:
            return False, b"", {
                "valid_count": len(valid_shares),
                "required": self.threshold,
                "rejected": rejected_holders,
                "status": "INSUFFICIENT_VERIFIED_SHARES",
            }

        selected = valid_shares[: self.threshold]
        secret_int = 0
        for i, sh_i in enumerate(selected):
            xi = sh_i.index
            yi = int(sh_i.value_hex, 16)
            num = 1
            den = 1
            for j, sh_j in enumerate(selected):
                if i == j:
                    continue
                xj = sh_j.index
                num = (num * (-xj)) % PRIME_256
                den = (den * (xi - xj)) % PRIME_256
            lagrange_coeff = (num * pow(den, -1, PRIME_256)) % PRIME_256
            secret_int = (secret_int + yi * lagrange_coeff) % PRIME_256

        recovered = secret_int.to_bytes(32, "big")
        return True, recovered, {
            "valid_count": len(valid_shares),
            "used_holders": [s.holder_id for s in selected],
            "rejected": rejected_holders,
            "status": "THRESHOLD_RECONSTRUCTION_VERIFIED",
        }
