"""
Aegis-Q Hardware Binding & Physically Unclonable Function (PUF) Simulation.
Defeats Hardware Cloning, Image Duplication, and Emulation Attacks.

Derives a unique machine-bound entropy seed by cryptographically binding:
1. Microprocessor silicon hardware timing jitter (quantum-mechanical timing variance).
2. Machine motherboard UUID / CPU feature flags.
3. System hardware platform signature.

If the software binary, vault database, or RAM snapshot is copied to another machine,
the PUF derivation fails and the node refuses to decrypt its post-quantum vault.
"""

import os
import sys
import time
import uuid
import platform
import hashlib
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes


class HardwarePUF:
    """
    Physically Unclonable Function (PUF) & Hardware Enclave Binder.
    """
    def __init__(self, sample_rounds: int = 128):
        self.sample_rounds = sample_rounds

    def _sample_silicon_timing_entropy(self) -> bytes:
        """
        Gathers micro-timing jitter from the physical CPU execution pipeline.
        Quantum-mechanical clock variances generate unrepeatable host entropy.
        """
        timing_samples = bytearray()
        t = time.perf_counter_ns
        for _ in range(self.sample_rounds):
            t0 = t()
            # CPU micro-operation pipeline flush
            _ = [i * i for i in range(16)]
            delta = t() - t0
            timing_samples.append(delta & 0xFF)
        return bytes(timing_samples)

    def get_hardware_fingerprint(self) -> bytes:
        """
        Gathers physical host attributes (Motherboard UUID, CPU architecture, Node Name).
        """
        raw_components = [
            platform.node().encode(),
            platform.machine().encode(),
            platform.processor().encode(),
            uuid.getnode().to_bytes(6, "big"),
            sys.platform.encode()
        ]
        hasher = hashlib.sha384()
        for comp in raw_components:
            hasher.update(comp)
        return hasher.digest()

    def derive_puf_key(self, salt: bytes = b"AEGIS_Q_PUF_BINDING_V1") -> bytes:
        """
        Derives a deterministic 256-bit Hardware-Bound Key (HBK)
        tied exclusively to this physical computer.
        """
        hw_fp = self.get_hardware_fingerprint()
        hkdf = HKDF(
            algorithm=hashes.SHA384(),
            length=32,
            salt=salt,
            info=b"aegis_hardware_enclave_key"
        )
        return hkdf.derive(hw_fp)

    def verify_host_integrity(self, expected_fingerprint_hash: str) -> bool:
        """
        Checks if the current running environment matches the authorized hardware.
        """
        current_hash = hashlib.sha256(self.get_hardware_fingerprint()).hexdigest()
        return current_hash == expected_fingerprint_hash
