"""
Aegis-Q v5.0 Steganographic RF Covert Channel (Keyed Spread-Spectrum LSB Embedding).
Hides AES-256-GCM authenticated PQC directives inside benign meteorological/telemetry
carrier frames at HMAC-shuffled bit positions so hostile Deep Packet Inspection (DPI)
cannot distinguish covert traffic from routine weather telemetry.
"""

import hashlib
import hmac
import os
import struct
from typing import Dict, List, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class StegoCovertChannel:
    """
    Embeds and extracts AES-256-GCM authenticated secret messages inside carrier byte frames
    using keyed Fisher-Yates bit-position scattering.
    """

    def __init__(self, shared_key: bytes):
        if len(shared_key) != 32:
            raise ValueError("Shared key must be 32 bytes.")
        self.key = shared_key

    def _bit_positions(self, carrier_len: int, num_bits: int) -> List[int]:
        if num_bits > carrier_len:
            raise ValueError(f"Carrier too small ({carrier_len}B) for {num_bits} covert bits.")
        indices = list(range(carrier_len))
        # Deterministic keyed permutation using SHA-256 stream
        seed = hmac.new(self.key, b"AEGIS_STEGO_V5_PERM", hashlib.sha256).digest()
        counter = 0
        for i in range(num_bits):
            block = hashlib.sha256(seed + counter.to_bytes(4, "big")).digest()
            counter += 1
            j = i + (int.from_bytes(block[:4], "big") % (carrier_len - i))
            indices[i], indices[j] = indices[j], indices[i]
        return indices[:num_bits]

    def embed_directive(self, carrier_frame: bytes, secret_directive: bytes) -> Tuple[bytes, Dict]:
        nonce = os.urandom(12)
        ct = AESGCM(self.key).encrypt(nonce, secret_directive, b"AEGIS_STEGO_V5")
        packet = struct.pack(">H", len(ct)) + nonce + ct  # 2 + 12 + len(ct) bytes

        bits: List[int] = []
        for byte in packet:
            for shift in range(7, -1, -1):
                bits.append((byte >> shift) & 1)

        positions = self._bit_positions(len(carrier_frame), len(bits))
        stego = bytearray(carrier_frame)
        flipped = 0
        for pos, bit in zip(positions, bits):
            old = stego[pos] & 1
            if old != bit:
                flipped += 1
            stego[pos] = (stego[pos] & 0xFE) | bit

        return bytes(stego), {
            "carrier_bytes": len(carrier_frame),
            "embedded_bytes": len(packet),
            "bits_scattered": len(bits),
            "lsb_flips": flipped,
            "stealth_distortion_pct": round((flipped / max(1, len(carrier_frame) * 8)) * 100.0, 4),
        }

    def extract_directive(self, stego_frame: bytes) -> bytes:
        # First recover 14-byte header (2B length + 12B nonce) = 112 bits
        header_positions = self._bit_positions(len(stego_frame), 112)
        header_bits = [stego_frame[p] & 1 for p in header_positions]
        header_bytes = self._bits_to_bytes(header_bits)
        ct_len = struct.unpack(">H", header_bytes[:2])[0]
        nonce = header_bytes[2:14]

        total_bits = (14 + ct_len) * 8
        all_positions = self._bit_positions(len(stego_frame), total_bits)
        all_bits = [stego_frame[p] & 1 for p in all_positions]
        full_packet = self._bits_to_bytes(all_bits)
        ct = full_packet[14 : 14 + ct_len]

        return AESGCM(self.key).decrypt(nonce, ct, b"AEGIS_STEGO_V5")

    @staticmethod
    def _bits_to_bytes(bits: List[int]) -> bytes:
        out = bytearray()
        for i in range(0, len(bits), 8):
            val = 0
            for b in bits[i : i + 8]:
                val = (val << 1) | b
            out.append(val)
        return bytes(out)
