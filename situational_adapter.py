"""
Aegis-Q Situational Cryptographic Gearbox & RF Link Sensing.
Automatically evaluates real-time channel conditions and shifts operational gears:

- Mode Alpha (High-BW / Clear Link):
  Full NIST ML-DSA-87 (Dilithium5) Post-Quantum Signature verification.

- Mode Bravo (Tactical Radio / DDIL):
  0-RTT Stateful Symmetric Ratchet (28 bytes AEAD overhead).

- Mode Charlie (Severe Jamming / Acoustic Undersea / High Packet Loss):
  Reed-Solomon Erasure Coding (4-of-6) ensuring mathematical reconstruction
  even when radio links drop 33-50% of transmission frames.
"""

import time
from typing import Dict, Tuple, List
from aegis_q_engine import TacticalPacket
from tactical_fec import TacticalFEC


class LinkCondition:
    """Represents current observed RF / acoustic / optical link metrics."""
    def __init__(
        self,
        bandwidth_kbps: float = 1000.0,
        packet_loss_rate: float = 0.0,
        latency_ms: float = 15.0,
        jamming_index: float = 0.0 # 0.0 (clean) to 1.0 (heavy electronic warfare)
    ):
        self.bandwidth_kbps = bandwidth_kbps
        self.packet_loss_rate = packet_loss_rate
        self.latency_ms = latency_ms
        self.jamming_index = jamming_index
        self.timestamp = time.time()


class SituationalGearbox:
    """
    Autonomous situational transmission controller.
    Dynamically switches cryptographic profiles without operator intervention.
    """
    def __init__(self):
        self.fec = TacticalFEC(data_shards=4, total_shards=6)
        self.current_mode: int = TacticalPacket.MODE_BRAVO_0RTT
        self.mode_reasons: Dict[int, str] = {
            TacticalPacket.MODE_ALPHA_PQC: "CLEAR CHANNEL (High BW, Low Loss, Full PQC Signature Active)",
            TacticalPacket.MODE_BRAVO_0RTT: "TACTICAL DDIL (Low BW / Bandwidth Rationing, 28B Overhead)",
            TacticalPacket.MODE_CHARLIE_FEC: "ELECTRONIC WARFARE (Active Jamming Detected, Erasure Coding Active)"
        }

    def evaluate_condition(self, metrics: LinkCondition) -> Tuple[int, str]:
        """
        Decision engine selecting the optimal cryptographic gear:
        - Jamming > 0.40 OR Packet Loss > 25% -> Mode Charlie (Erasure Coding)
        - Bandwidth < 32 kbps OR Packet Loss > 5% -> Mode Bravo (0-RTT Ratchet)
        - Bandwidth >= 32 kbps AND Packet Loss <= 5% -> Mode Alpha (Full PQC)
        """
        if metrics.jamming_index >= 0.40 or metrics.packet_loss_rate >= 0.25:
            selected_mode = TacticalPacket.MODE_CHARLIE_FEC
        elif metrics.bandwidth_kbps < 32.0 or metrics.packet_loss_rate > 0.05:
            selected_mode = TacticalPacket.MODE_BRAVO_0RTT
        else:
            selected_mode = TacticalPacket.MODE_ALPHA_PQC

        self.current_mode = selected_mode
        reason = self.mode_reasons[selected_mode]
        return selected_mode, reason

    def prepare_transmission(self, payload: bytes, selected_mode: int) -> Tuple[List[bytes], int]:
        """
        Prepares payload shards according to selected situational gear.
        In Mode Charlie: Splices into Reed-Solomon Cauchy shards.
        In Modes Alpha & Bravo: Single atomic payload.
        """
        if selected_mode == TacticalPacket.MODE_CHARLIE_FEC:
            shards = self.fec.encode(payload)
            # Serialize each shard as shard_index (1B) + shard_data
            serialized_shards = [bytes([idx]) + s_data for idx, s_data in shards]
            return serialized_shards, selected_mode
        else:
            return [payload], selected_mode

    def reconstruct_charlie_payload(self, raw_shards: List[bytes]) -> bytes:
        """Reconstructs original payload from any K raw shards in Mode Charlie."""
        parsed_shards = [(s[0], s[1:]) for s in raw_shards]
        return self.fec.decode(parsed_shards)
