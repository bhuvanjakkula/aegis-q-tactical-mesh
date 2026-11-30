"""
Aegis-Q v5.0 Behavioral AI Anomaly & Zero-Day Intrusion Sentinel.
Combines multi-feature Z-score deviation, Shannon byte-entropy analysis, and
inter-arrival timing jitter profiling to detect APT covert exfiltration,
timing side-channel probes, and DDoS bursts even when packets pass crypto auth.
"""

import math
from typing import Dict, List


class AIAnomalySentinel:
    """
    Lightweight, deterministic behavioral IDS tailored for DDIL tactical mesh edge nodes.
    """

    # Baseline nominal tactical traffic profile
    BASELINE = {
        "packet_rate_pps": (18.0, 4.5),     # mean, std
        "payload_entropy": (4.6, 0.7),      # bits/byte (0..8)
        "jitter_ms": (6.0, 2.2),            # timing variance
        "outbound_ratio": (0.45, 0.12),     # egress / total traffic
    }

    @staticmethod
    def shannon_entropy(data: bytes) -> float:
        if not data:
            return 0.0
        counts: Dict[int, int] = {}
        for b in data:
            counts[b] = counts.get(b, 0) + 1
        n = len(data)
        return round(-sum((c / n) * math.log2(c / n) for c in counts.values()), 3)

    def evaluate_flow(
        self,
        node_id: str,
        packet_rate_pps: float,
        payload_entropy: float,
        jitter_ms: float,
        outbound_ratio: float,
    ) -> Dict:
        features = {
            "packet_rate_pps": float(packet_rate_pps),
            "payload_entropy": float(payload_entropy),
            "jitter_ms": float(jitter_ms),
            "outbound_ratio": float(outbound_ratio),
        }

        z_scores: Dict[str, float] = {}
        for key, val in features.items():
            mean, std = self.BASELINE[key]
            z_scores[key] = round(abs(val - mean) / max(std, 1e-6), 2)

        # Composite RMS Z-score mapped to 0..100 threat score
        rms_z = math.sqrt(sum(z * z for z in z_scores.values()) / len(z_scores))
        risk_score = min(100, int(round(rms_z * 18.0)))

        # Threat vector classification
        vectors: List[str] = []
        if z_scores["outbound_ratio"] >= 2.5 and payload_entropy >= 7.2:
            vectors.append("COVERT_ENCRYPTED_EXFILTRATION")
        if packet_rate_pps >= 60.0:
            vectors.append("VOLUMETRIC_DDOS_FLOOD")
        if jitter_ms <= 0.4 and packet_rate_pps >= 10.0:
            vectors.append("PERIODIC_APT_C2_BEACON")
        if jitter_ms >= 35.0:
            vectors.append("TIMING_SIDE_CHANNEL_PROBE")

        if risk_score >= 70 or len(vectors) >= 2:
            verdict = "CRITICAL_INTRUSION_QUARANTINE"
            action = "DROP_AT_eBPF_XDP + REVOKE_SESSION_KEYS"
        elif risk_score >= 40 or vectors:
            verdict = "ELEVATED_ANOMALY_INSPECT"
            action = "TRIGGER_ZKP_REATTESTATION + RATE_LIMIT"
        else:
            verdict = "NOMINAL_BEHAVIOR"
            action = "ALLOW_CONTINUOUS_MONITORING"

        return {
            "node_id": node_id,
            "risk_score": risk_score,
            "verdict": verdict,
            "recommended_action": action,
            "detected_vectors": vectors or ["NONE"],
            "z_scores": z_scores,
        }
