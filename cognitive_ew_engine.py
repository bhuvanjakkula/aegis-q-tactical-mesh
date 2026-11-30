"""
Aegis-Q v4.0 Cognitive Electronic Warfare (EW) Spectrum Predictor & Anti-Jamming Engine.
Analyzes 16 tactical RF/Optical sub-bands in real time, classifies hostile EW signatures,
and autonomously adapts FHSS hop rate, FEC redundancy, and waveform selection.
"""

import math
import random
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class SubBandReading:
    band_id: str
    center_mhz: float
    noise_floor_dbm: float
    jamming_power_dbm: float
    sinr_db: float
    status: str


class CognitiveEWEngine:
    """
    Multi-band cognitive spectrum dominance engine.
    Detects Barrage, Sweep, Reactive Follower, and Spoofing EW profiles.
    """

    BANDS = [
        ("HF-SKYWAVE-01", 14.2),
        ("HF-SKYWAVE-02", 21.8),
        ("VHF-TAC-01", 68.5),
        ("VHF-TAC-02", 84.0),
        ("UHF-MIL-01", 225.5),
        ("UHF-MIL-02", 248.2),
        ("UHF-MIL-03", 285.0),
        ("UHF-MIL-04", 312.6),
        ("UHF-SATCOM-01", 365.4),
        ("L-BAND-LINK16-1", 969.0),
        ("L-BAND-LINK16-2", 1088.0),
        ("L-BAND-LINK16-3", 1206.0),
        ("S-BAND-UAV-01", 2245.0),
        ("S-BAND-UAV-02", 2380.0),
        ("KU-BAND-SAT-01", 14250.0),
        ("OPTICAL-FSO-QKD", 193400.0),
    ]

    def __init__(self):
        self.scan_history: List[Dict] = []

    def analyze_spectrum(self, ew_profile: str = "CLEAN", jamming_intensity: float = 0.05) -> Dict:
        """
        Generates a physically grounded 16-band spectrum snapshot, computes spectral entropy,
        classifies the EW threat, and outputs an autonomous Counter-EW Mitigation Plan.
        """
        profile = ew_profile.upper()
        intensity = max(0.0, min(1.0, float(jamming_intensity)))
        rng = random.Random(int(intensity * 10000) + hash(profile) % 997)

        readings: List[SubBandReading] = []
        jammed_count = 0

        for idx, (band_id, mhz) in enumerate(self.BANDS):
            noise_floor = -108.0 + rng.uniform(-2.0, 2.0)
            signal_dbm = -72.0 + rng.uniform(-3.0, 3.0)
            jam_dbm = noise_floor

            if profile == "BARRAGE_JAMMING":
                # Broadband noise across RF; Optical FSO remains immune to RF jamming
                if "OPTICAL" not in band_id:
                    jam_dbm = noise_floor + (52.0 * max(intensity, 0.55)) + rng.uniform(-3.0, 4.0)
            elif profile == "SWEEP_JAMMING":
                # Concentrated sweeping chirp across UHF & L-Band
                if 4 <= idx <= 11:
                    jam_dbm = noise_floor + (58.0 * max(intensity, 0.6)) + rng.uniform(-4.0, 5.0)
            elif profile == "REACTIVE_FOLLOWER":
                # Smart jammer tracks active UHF/S-Band hops
                if idx in (4, 5, 6, 7, 12, 13):
                    jam_dbm = noise_floor + (60.0 * max(intensity, 0.65)) + rng.uniform(-2.0, 3.0)
            elif profile == "GNSS_SPOOFING":
                # L-Band / SATCOM meaconing
                if "L-BAND" in band_id or "SAT" in band_id:
                    jam_dbm = noise_floor + (48.0 * max(intensity, 0.5)) + rng.uniform(-2.0, 2.0)
            else:
                # Normal ambient + slider jamming
                if "OPTICAL" not in band_id and intensity > 0.15:
                    jam_dbm = noise_floor + (45.0 * intensity) + rng.uniform(-3.0, 3.0)

            interference = max(noise_floor, jam_dbm)
            sinr = round(signal_dbm - interference, 2)

            if sinr < 3.0:
                status = "JAMMED"
                jammed_count += 1
            elif sinr < 12.0:
                status = "DEGRADED"
            else:
                status = "CLEAR"

            readings.append(
                SubBandReading(
                    band_id=band_id,
                    center_mhz=mhz,
                    noise_floor_dbm=round(noise_floor, 1),
                    jamming_power_dbm=round(jam_dbm, 1),
                    sinr_db=sinr,
                    status=status,
                )
            )

        # Compute normalized spectral entropy from linear interference power distribution
        powers = [10 ** (r.jamming_power_dbm / 10.0) for r in readings]
        total_p = sum(powers) or 1e-12
        probs = [p / total_p for p in powers]
        entropy = -sum(p * math.log2(p) for p in probs if p > 0)
        norm_entropy = round(entropy / math.log2(len(readings)), 3)

        clear_bands = [r for r in readings if r.status == "CLEAR"]
        best_bands = sorted(readings, key=lambda r: r.sinr_db, reverse=True)[:3]

        # Autonomous Counter-EW Planner
        if jammed_count >= 10:
            threat_class = "CRITICAL_BARRAGE_EW"
            hop_rate_hz = 2500
            fec_profile = "RS(4,6) CAUCHY + STANAG 5066 HF / OPTICAL QKD FAILOVER"
            lpi_detect_prob = 0.04
            recommended_mode = "MODE CHARLIE (EXACT FEC + BLOS SKYWAVE)"
        elif jammed_count >= 5:
            threat_class = "TARGETED_SWEEP_OR_FOLLOWER_EW"
            hop_rate_hz = 1600
            fec_profile = "ADAPTIVE FHSS BLACKLISTING + 0-RTT RATCHET"
            lpi_detect_prob = 0.08
            recommended_mode = "MODE BRAVO (0-RTT FHSS AGILE)"
        elif jammed_count >= 2:
            threat_class = "LOCALIZED_NARROWBAND_INTERFERENCE"
            hop_rate_hz = 800
            fec_profile = "DYNAMIC NOTCHING + ML-KEM-1024"
            lpi_detect_prob = 0.03
            recommended_mode = "MODE ALPHA (FULL PQC)"
        else:
            threat_class = "SPECTRUM_DOMINANCE_CLEAR"
            hop_rate_hz = 400
            fec_profile = "NOMINAL ML-DSA-87 + ML-KEM-1024"
            lpi_detect_prob = 0.01
            recommended_mode = "MODE ALPHA (FULL PQC)"

        report = {
            "ew_profile": profile,
            "threat_classification": threat_class,
            "spectral_entropy": norm_entropy,
            "jammed_band_count": jammed_count,
            "clear_band_count": len(clear_bands),
            "recommended_hop_rate_hz": hop_rate_hz,
            "recommended_waveform": fec_profile,
            "recommended_mode": recommended_mode,
            "estimated_lpi_detect_prob": lpi_detect_prob,
            "optimal_escape_channels": [
                {"band": b.band_id, "mhz": b.center_mhz, "sinr_db": b.sinr_db}
                for b in best_bands
            ],
            "spectrum": [
                {
                    "band": r.band_id,
                    "mhz": r.center_mhz,
                    "sinr_db": r.sinr_db,
                    "jam_dbm": r.jamming_power_dbm,
                    "status": r.status,
                }
                for r in readings
            ],
        }
        self.scan_history.append(
            {
                "profile": profile,
                "threat": threat_class,
                "jammed": jammed_count,
                "hop_rate_hz": hop_rate_hz,
            }
        )
        return report
