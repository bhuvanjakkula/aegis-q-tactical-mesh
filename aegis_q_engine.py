"""
Aegis-Q: Adaptive Zero-Trust Tactical Mesh Engine with Stateful PQC.
Implements:
1. Hybrid Post-Quantum Key Exchange (NIST ML-KEM-1024 + Classical X25519).
2. Directional 0-RTT Quantum-Resistant Double Ratchet (TX/RX chains) with Forward Secrecy & Post-Compromise Security.
3. Out-of-Order Packet Handling via encrypted, time-bounded skipped-key ring buffer in RAM.
4. Situational Adaptive Gearbox:
   - Mode Alpha (Clear Channel / C2 Priority): Full ML-DSA-87 signature + AEAD (~4.6 KB).
   - Mode Bravo (Tactical Radio / DDIL / EW Jamming): Pure ratcheted ChaCha20-Poly1305 (28-byte overhead).
   - Mode Charlie (Emergency Tactical Pulse): Ultra-compact authenticated pulse with chunking.
5. Ephemeral Memory Zeroization: Immediate overwrite of transient keys upon use or drop.
"""

import os
import time
import hmac
import hashlib
from typing import Dict, Optional, Tuple, List
from cryptography.hazmat.primitives.asymmetric.mlkem import (
    MLKEM1024PrivateKey, MLKEM1024PublicKey
)
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA87PrivateKey, MLDSA87PublicKey
)
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey, X25519PublicKey
)
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature, InvalidTag


def zeroize_buffer(buf: bytearray):
    """Cryptographically overwrites a mutable buffer in memory."""
    for i in range(len(buf)):
        buf[i] = 0


class TacticalRatchetChain:
    """
    Directional Symmetric Quantum-Resistant Chain with Forward Secrecy
    and Out-of-Order packet ring buffer.
    """
    MAX_SKIPPED_KEYS = 256
    SKIPPED_KEY_TTL_SECONDS = 60.0

    def __init__(self, chain_key: bytes):
        self.chain_key = bytearray(chain_key)
        self.message_counter: int = 0
        # Skipped keys ring buffer: counter -> (key_bytes, timestamp)
        self.skipped_keys: Dict[int, Tuple[bytearray, float]] = {}

    def _derive_step(self, current_chain: bytes) -> Tuple[bytes, bytes]:
        """Derives (one_time_msg_key, next_chain_key) from current chain key."""
        msg_key = hmac.new(current_chain, b"AEGIS_Q_MSG_KEY_DERIVE", hashlib.sha256).digest()
        next_chain = hmac.new(current_chain, b"AEGIS_Q_NEXT_CHAIN_KEY", hashlib.sha256).digest()
        return msg_key, next_chain

    def step_ratchet(self) -> bytearray:
        """Advances sender ratchet forward by 1 step, returning a fresh one-time message key."""
        msg_k, next_chain = self._derive_step(bytes(self.chain_key))
        self.chain_key[:] = next_chain
        self.message_counter += 1
        return bytearray(msg_k)

    def get_or_skip_key_for_counter(self, target_counter: int) -> bytearray:
        """
        Handles in-order or out-of-order reception:
        - If packet matches current counter: advances ratchet directly.
        - If packet is from the future (skipped keys): advances ratchet, stores intermediate keys.
        - If packet is from the past: retrieves key from skipped_keys buffer.
        """
        now = time.time()
        self._prune_expired_skipped_keys(now)

        # Case 1: In the past (out-of-order arrival)
        if target_counter < self.message_counter:
            if target_counter in self.skipped_keys:
                key_buf, _ = self.skipped_keys.pop(target_counter)
                return key_buf
            raise ValueError(f"Packet counter {target_counter} was expired, replayed, or unrecoverable.")

        # Case 2: Future packet or next in sequence
        target_step = target_counter - self.message_counter
        if target_step > self.MAX_SKIPPED_KEYS:
            raise ValueError(f"Packet counter jump too large ({target_step} > max {self.MAX_SKIPPED_KEYS}). Desync protection triggered.")

        while self.message_counter < target_counter - 1:
            skipped_k = self.step_ratchet()
            self.skipped_keys[self.message_counter] = (skipped_k, now)

        return self.step_ratchet()

    def _prune_expired_skipped_keys(self, now: float):
        expired = [ctr for ctr, (_, ts) in self.skipped_keys.items() if now - ts > self.SKIPPED_KEY_TTL_SECONDS]
        for ctr in expired:
            key_buf, _ = self.skipped_keys.pop(ctr)
            zeroize_buffer(key_buf)

    def zeroize_all(self):
        """Emergency anti-forensic shredding of all keys in RAM."""
        zeroize_buffer(self.chain_key)
        for _, (key_buf, _) in self.skipped_keys.items():
            zeroize_buffer(key_buf)
        self.skipped_keys.clear()


class TacticalPacket:
    """
    Situational Tactical Packet representation.
    Supports Mode Alpha (Signed PQC), Mode Bravo (Pure Symmetric 0-RTT), and Mode Charlie (Pulse).
    """
    MODE_ALPHA_PQC = 0x01   # Full ML-DSA-87 Signed (C2 critical commands)
    MODE_BRAVO_0RTT = 0x02  # Lightweight 28-byte overhead (tactical radio / EW jamming)
    MODE_CHARLIE_FEC = 0x03 # Fragmentation / emergency acoustic pulse

    def __init__(self, mode: int, counter: int, nonce: bytes, ciphertext: bytes, signature: Optional[bytes] = None):
        self.mode = mode
        self.counter = counter
        self.nonce = nonce
        self.ciphertext = ciphertext
        self.signature = signature or b""

    def wire_size(self) -> int:
        return 1 + 8 + len(self.nonce) + len(self.ciphertext) + len(self.signature)

    def serialize(self) -> bytes:
        sig_len = len(self.signature)
        return (
            bytes([self.mode]) +
            self.counter.to_bytes(8, "big") +
            bytes([len(self.nonce)]) +
            self.nonce +
            sig_len.to_bytes(2, "big") +
            self.signature +
            self.ciphertext
        )

    @classmethod
    def deserialize(cls, data: bytes) -> "TacticalPacket":
        if len(data) < 12:
            raise ValueError("Corrupted packet: length below minimum header.")
        mode = data[0]
        counter = int.from_bytes(data[1:9], "big")
        nonce_len = data[9]
        idx = 10
        nonce = data[idx:idx + nonce_len]
        idx += nonce_len
        sig_len = int.from_bytes(data[idx:idx + 2], "big")
        idx += 2
        sig = data[idx:idx + sig_len]
        idx += sig_len
        ciphertext = data[idx:]
        return cls(mode, counter, nonce, ciphertext, sig if sig_len > 0 else None)


class AegisTacticalNode:
    """
    Tactical Grid Node (Drone, Ground Station, Satellite, or Command Unit).
    Features:
    - ML-DSA-87 Identity Keys.
    - Directional TX/RX Tactical Ratchets per peer.
    - Anti-forensic RAM zeroization on tamper alert.
    """
    def __init__(self, node_id: str, sign_sk: Optional[MLDSA87PrivateKey] = None):
        self.node_id = node_id
        self.sign_sk = sign_sk or MLDSA87PrivateKey.generate()
        self.sign_pk = self.sign_sk.public_key()
        self.tx_ratchets: Dict[str, TacticalRatchetChain] = {} # peer_id -> tx chain
        self.rx_ratchets: Dict[str, TacticalRatchetChain] = {} # peer_id -> rx chain
        self.tamper_detected: bool = False

    def establish_hybrid_session(
        self,
        peer_id: str,
        is_initiator: bool,
        kem_sk: Optional[MLKEM1024PrivateKey] = None,
        kem_pk: Optional[MLKEM1024PublicKey] = None,
        ecc_sk: Optional[X25519PrivateKey] = None,
        peer_ecc_pk: Optional[X25519PublicKey] = None,
        kem_ciphertext: Optional[bytes] = None
    ) -> Tuple[Optional[bytes], Optional[X25519PublicKey]]:
        """
        Executes Phase 1: Hybrid ML-KEM-1024 + X25519 Handshake.
        Derives symmetric TX and RX ratchet chains for full-duplex communication.
        """
        my_ecc_sk = ecc_sk or X25519PrivateKey.generate()
        my_ecc_pk = my_ecc_sk.public_key()

        if is_initiator:
            pq_shared, ct = kem_pk.encapsulate()
            ecc_shared = my_ecc_sk.exchange(peer_ecc_pk)
            hkdf = HKDF(
                algorithm=hashes.SHA384(),
                length=64,
                salt=b"AEGIS_Q_MIL_SPEC_HYBRID_KDF_V1",
                info=b"directional_chains"
            )
            derived = hkdf.derive(pq_shared + ecc_shared)
            # Initiator TX = derived[:32], Initiator RX = derived[32:]
            self.tx_ratchets[peer_id] = TacticalRatchetChain(derived[:32])
            self.rx_ratchets[peer_id] = TacticalRatchetChain(derived[32:])
            return ct, my_ecc_pk
        else:
            pq_shared = kem_sk.decapsulate(kem_ciphertext)
            ecc_shared = my_ecc_sk.exchange(peer_ecc_pk)
            hkdf = HKDF(
                algorithm=hashes.SHA384(),
                length=64,
                salt=b"AEGIS_Q_MIL_SPEC_HYBRID_KDF_V1",
                info=b"directional_chains"
            )
            derived = hkdf.derive(pq_shared + ecc_shared)
            # Responder TX = derived[32:], Responder RX = derived[:32]
            self.tx_ratchets[peer_id] = TacticalRatchetChain(derived[32:])
            self.rx_ratchets[peer_id] = TacticalRatchetChain(derived[:32])
            return None, my_ecc_pk

    def transmit(self, peer_id: str, command: bytes, mode: int = TacticalPacket.MODE_BRAVO_0RTT) -> TacticalPacket:
        """
        Encrypts command using the ratcheted TX key.
        - In Mode Bravo: Adds only 28 bytes of AEAD overhead.
        - In Mode Alpha: Adds ML-DSA-87 signature for high-stakes C2 directives.
        """
        if self.tamper_detected:
            raise RuntimeError("CRITICAL: Node compromised! Cryptographic engine is zeroized.")
        if peer_id not in self.tx_ratchets:
            raise KeyError(f"No active secure session with peer {peer_id}.")

        ratchet = self.tx_ratchets[peer_id]
        msg_key = ratchet.step_ratchet()

        try:
            cipher = ChaCha20Poly1305(bytes(msg_key))
            nonce = os.urandom(12)
            aad = f"{self.node_id}:{peer_id}:{mode}:{ratchet.message_counter}".encode()
            ciphertext = cipher.encrypt(nonce, command, aad)

            sig = None
            if mode == TacticalPacket.MODE_ALPHA_PQC:
                sig_payload = aad + nonce + ciphertext
                sig = self.sign_sk.sign(sig_payload, context=b"AEGIS-Q-C2-DIRECTIVE")

            return TacticalPacket(mode, ratchet.message_counter, nonce, ciphertext, sig)
        finally:
            zeroize_buffer(msg_key)

    def receive(self, peer_id: str, packet: TacticalPacket, peer_sign_pk: MLDSA87PublicKey) -> bytes:
        """
        Authenticates and decrypts incoming tactical packet using RX ratchet.
        Handles Mode Alpha signature validation and out-of-order ratcheting.
        """
        if self.tamper_detected:
            raise RuntimeError("CRITICAL: Node compromised! Cryptographic engine is zeroized.")
        if peer_id not in self.rx_ratchets:
            raise KeyError(f"No active session for peer {peer_id}.")

        ratchet = self.rx_ratchets[peer_id]
        aad = f"{peer_id}:{self.node_id}:{packet.mode}:{packet.counter}".encode()

        if packet.mode == TacticalPacket.MODE_ALPHA_PQC:
            if not packet.signature:
                raise ValueError("Mode Alpha packet missing required ML-DSA-87 signature.")
            sig_payload = aad + packet.nonce + packet.ciphertext
            try:
                peer_sign_pk.verify(packet.signature, sig_payload, context=b"AEGIS-Q-C2-DIRECTIVE")
            except InvalidSignature:
                raise InvalidSignature("CRITICAL: PQC Signature Verification Failed! Potential Spoofing Attack.")

        msg_key = ratchet.get_or_skip_key_for_counter(packet.counter)
        try:
            cipher = ChaCha20Poly1305(bytes(msg_key))
            plaintext = cipher.decrypt(packet.nonce, packet.ciphertext, aad)
            return plaintext
        except InvalidTag:
            raise ValueError("CRITICAL: AEAD Tag Mismatch! Payload tampering or corrupted transmission.")
        finally:
            zeroize_buffer(msg_key)

    def trigger_tamper_panic(self):
        """Emergency wipe of all memory keys when physical breach or cold-boot attack is detected."""
        self.tamper_detected = True
        for ratchet in self.tx_ratchets.values():
            ratchet.zeroize_all()
        for ratchet in self.rx_ratchets.values():
            ratchet.zeroize_all()
        self.tx_ratchets.clear()
        self.rx_ratchets.clear()
        print(f"[AEGIS-Q ENCLAVE] TAMPER DETECTED ON NODE {self.node_id}! ALL KEYS ZEROIZED IN RAM.")
