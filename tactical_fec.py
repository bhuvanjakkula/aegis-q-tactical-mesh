"""
Aegis-Q Tactical Forward Error Correction (FEC): Mode Charlie Erasure Coding.
Designed for Electronic Warfare (EW), acoustic underwater comms, and heavy jamming.

Implements an M-of-N Reed-Solomon style Cauchy/Vandermonde Erasure Coding scheme over GF(2^8):
- Divides any tactical command into M data fragments and generates (N - M) parity fragments.
- Any M fragments received (in any order, even with up to N - M lost due to RF jamming)
  are mathematically sufficient to reconstruct 100% of the original command with ZERO retransmission.
"""

from typing import List, Tuple, Optional


class GF256:
    """Galois Field GF(2^8) arithmetic for cryptographic erasure coding."""
    POLYNOMIAL = 0x11D # x^8 + x^4 + x^3 + x^2 + 1 (standard AES/RS generator)

    def __init__(self):
        self.exp = [0] * 512
        self.log = [0] * 256
        x = 1
        for i in range(255):
            self.exp[i] = x
            self.exp[i + 255] = x
            self.log[x] = i
            x <<= 1
            if x & 0x100:
                x ^= self.POLYNOMIAL
        self.log[0] = 0

    def mul(self, a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        return self.exp[self.log[a] + self.log[b]]

    def div(self, a: int, b: int) -> int:
        if b == 0:
            raise ZeroDivisionError("GF(2^8) division by zero")
        if a == 0:
            return 0
        return self.exp[self.log[a] - self.log[b] + 255]

    def inv(self, a: int) -> int:
        if a == 0:
            raise ZeroDivisionError("Zero has no multiplicative inverse in GF(2^8)")
        return self.exp[255 - self.log[a]]


gf = GF256()


class TacticalFEC:
    """
    Reed-Solomon Cauchy Erasure Codec for battlefield packet fragmentation.
    Example: 4 data shares + 2 parity shares (4-of-6).
    Tolerates up to 33.3% packet destruction under active EW jamming.
    """
    def __init__(self, data_shards: int = 4, total_shards: int = 6):
        if data_shards > total_shards:
            raise ValueError("Data shards cannot exceed total shards.")
        if total_shards > 255:
            raise ValueError("Total shards cannot exceed 255 in GF(2^8).")
        self.k = data_shards
        self.n = total_shards
        self.matrix = self._generate_cauchy_matrix(self.n, self.k)

    def _generate_cauchy_matrix(self, rows: int, cols: int) -> List[List[int]]:
        """Constructs an invertible Cauchy matrix over GF(2^8)."""
        x = [i for i in range(rows)]
        y = [rows + j for j in range(cols)]
        matrix = []
        for r in range(rows):
            row = []
            for c in range(cols):
                denom = x[r] ^ y[c]
                row.append(gf.inv(denom))
            matrix.append(row)
        return matrix

    def encode(self, data: bytes) -> List[Tuple[int, bytes]]:
        """
        Encodes binary payload into N shards.
        Returns list of (shard_index, shard_bytes).
        """
        # Prefix data with 4-byte original length
        prefixed = len(data).to_bytes(4, "big") + data
        # Pad data so it divides evenly into K shards
        shard_len = (len(prefixed) + self.k - 1) // self.k
        padded_len = shard_len * self.k
        padded = prefixed.ljust(padded_len, b"\x00")

        # Split into K base data shards
        data_shards = [padded[i * shard_len:(i + 1) * shard_len] for i in range(self.k)]

        # Generate all N shards using Cauchy matrix
        encoded_shards: List[Tuple[int, bytes]] = []
        for r in range(self.n):
            shard_buf = bytearray(shard_len)
            for c in range(self.k):
                coef = self.matrix[r][c]
                ds = data_shards[c]
                for b_idx in range(shard_len):
                    shard_buf[b_idx] ^= gf.mul(coef, ds[b_idx])
            encoded_shards.append((r, bytes(shard_buf)))

        return encoded_shards

    def decode(self, received_shards: List[Tuple[int, bytes]]) -> bytes:
        """
        Reconstructs original data from ANY K shards out of N.
        """
        if len(received_shards) < self.k:
            raise ValueError(f"Insufficient shards for decoding: need {self.k}, received {len(received_shards)}.")

        # Take first K available shards
        shards = received_shards[:self.k]
        shard_len = len(shards[0][1])

        # Sub-matrix for selected shard indices
        sub_matrix = [self.matrix[idx] for idx, _ in shards]
        inv_matrix = self._invert_matrix(sub_matrix)

        # Reconstruct original K data shards
        reconstructed_data = bytearray()
        for r in range(self.k):
            row_buf = bytearray(shard_len)
            for c in range(self.k):
                coef = inv_matrix[r][c]
                target_shard = shards[c][1]
                for b_idx in range(shard_len):
                    row_buf[b_idx] ^= gf.mul(coef, target_shard[b_idx])
            reconstructed_data.extend(row_buf)

        # Parse original length header
        original_length = int.from_bytes(reconstructed_data[:4], "big")
        return bytes(reconstructed_data[4:4 + original_length])

    def _invert_matrix(self, m: List[List[int]]) -> List[List[int]]:
        """Gaussian elimination inversion over GF(2^8)."""
        dim = len(m)
        aug = [row[:] + [1 if i == j else 0 for j in range(dim)] for i, row in enumerate(m)]

        for i in range(dim):
            # Pivot
            pivot = aug[i][i]
            if pivot == 0:
                for k_idx in range(i + 1, dim):
                    if aug[k_idx][i] != 0:
                        aug[i], aug[k_idx] = aug[k_idx], aug[i]
                        pivot = aug[i][i]
                        break
            if pivot == 0:
                raise ValueError("Singular matrix cannot be inverted.")

            inv_pivot = gf.inv(pivot)
            for j in range(2 * dim):
                aug[i][j] = gf.mul(aug[i][j], inv_pivot)

            for k_idx in range(dim):
                if k_idx != i:
                    factor = aug[k_idx][i]
                    if factor != 0:
                        for j in range(2 * dim):
                            aug[k_idx][j] ^= gf.mul(factor, aug[i][j])

        return [row[dim:] for row in aug]
