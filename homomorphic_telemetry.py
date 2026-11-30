"""
Aegis-Q v5.0 Homomorphic Encrypted Tactical Telemetry Aggregator (Paillier PHE).
Allows untrusted intermediate satellite relays to compute exact fleet-wide sums
(fuel reserves, radar tracks, munitions, casualties) directly over encrypted ciphertexts
without ever decrypting or observing any individual tactical node's telemetry.

Mathematical Property:
  E(m1) * E(m2) mod n^2 == E(m1 + m2)
"""

import math
import secrets
from dataclasses import dataclass
from typing import Dict, List, Tuple


def _is_probable_prime(n: int, rounds: int = 16) -> bool:
    if n < 2:
        return False
    small_primes = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small_primes:
        if n == p:
            return True
        if n % p == 0:
            return False

    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1

    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _generate_prime(bits: int) -> int:
    while True:
        candidate = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if _is_probable_prime(candidate):
            return candidate


@dataclass(frozen=True)
class PaillierPublicKey:
    n: int
    g: int
    n_sq: int


@dataclass(frozen=True)
class PaillierPrivateKey:
    lam: int
    mu: int


class HomomorphicTelemetryAggregator:
    """
    Paillier additive homomorphic encryption engine for blind relay telemetry fusion.
    Uses 512-bit modulus (256-bit primes) by default for sub-10ms real-time tactical C2 execution,
    configurable up to 2048-bit for strategic offline enclaves.
    """

    def __init__(self, key_bits: int = 512):
        half = key_bits // 2
        p = _generate_prime(half)
        q = _generate_prime(half)
        while p == q:
            q = _generate_prime(half)

        n = p * q
        n_sq = n * n
        g = n + 1  # Standard Paillier optimization: L(g^lam mod n^2) == lam mod n
        lam = math.lcm(p - 1, q - 1)
        mu = pow(lam, -1, n)

        self.public_key = PaillierPublicKey(n=n, g=g, n_sq=n_sq)
        self._private_key = PaillierPrivateKey(lam=lam, mu=mu)

    def encrypt(self, value: int) -> int:
        if value < 0 or value >= self.public_key.n:
            raise ValueError("Plaintext telemetry integer must satisfy 0 <= m < n.")
        n = self.public_key.n
        n_sq = self.public_key.n_sq
        while True:
            r = secrets.randbelow(n - 1) + 1
            if math.gcd(r, n) == 1:
                break
        # With g = n + 1, g^m mod n^2 = (1 + m*n) mod n^2
        gm = (1 + value * n) % n_sq
        rn = pow(r, n, n_sq)
        return (gm * rn) % n_sq

    def homomorphic_sum(self, ciphertexts: List[int]) -> int:
        """
        Executed on an UNTRUSTED relay node using only the public key n^2.
        Zero decryption occurs on the relay.
        """
        if not ciphertexts:
            return self.encrypt(0)
        acc = 1
        n_sq = self.public_key.n_sq
        for c in ciphertexts:
            acc = (acc * c) % n_sq
        return acc

    def decrypt(self, ciphertext: int) -> int:
        """Executed exclusively inside HQ_COMMAND private enclave."""
        n = self.public_key.n
        n_sq = self.public_key.n_sq
        u = pow(ciphertext, self._private_key.lam, n_sq)
        l_u = (u - 1) // n
        return (l_u * self._private_key.mu) % n

    def aggregate_fleet_telemetry(self, node_readings: Dict[str, int]) -> Dict:
        """
        End-to-end blind aggregation:
        1. Each node encrypts its telemetry locally.
        2. Untrusted Satellite Relay multiplies ciphertexts modulo n^2.
        3. HQ decrypts the exact sum without ever learning individual node ciphertexts' plaintexts at relay.
        """
        encrypted_nodes = {}
        cipher_list = []
        for node_id, val in node_readings.items():
            c = self.encrypt(val)
            encrypted_nodes[node_id] = f"{c:x}"[:24] + "..."
            cipher_list.append(c)

        blind_sum_cipher = self.homomorphic_sum(cipher_list)
        decrypted_total = self.decrypt(blind_sum_cipher)
        expected_total = sum(node_readings.values())

        return {
            "modulus_bits": self.public_key.n.bit_length(),
            "node_count": len(node_readings),
            "encrypted_node_samples": encrypted_nodes,
            "relay_blind_ciphertext_prefix": f"{blind_sum_cipher:x}"[:28] + "...",
            "hq_decrypted_sum": decrypted_total,
            "exact_match": decrypted_total == expected_total,
            "relay_knowledge": "ZERO_PLAINTEXT_EXPOSED",
        }
