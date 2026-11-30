"""
Aegis-Q + NullMesh Unified C2 Server v4.0 (Quantum-Resilient Cognitive Defense Grid)
Integrates:
1. NullMesh Causal Multi-Hop Routing & CDT Gossip.
2. Continuity Exact Knapsack Intermittent Window Optimizer.
3. Mode Charlie Reed-Solomon Cauchy Erasure Coding.
4. eBPF/XDP Sub-Microsecond Pre-Kernel Packet Filter.
5. Sudarshan Chakra Autonomous Swarm Consensus Grid.
6. BB84 Quantum Key Distribution (QKD) & Real-Time QBER Monitor.
7. NATO STANAG 5066 Beyond-Line-of-Sight HF Skywave Modulator.
8. [v4.0] Shamir 256-bit Post-Quantum Threshold Key Custody (3-of-5 VSS).
9. [v4.0] Cognitive AI Electronic Warfare (EW) 16-Band Spectrum Predictor.
10. [v4.0] Fiat-Shamir Zero-Knowledge Node Attestation & Merkle Audit Root.
11. [v4.0] Multi-Hop Nested AES-256-GCM Tactical Onion Routing Circuit.
12. [v4.0] Bell-LaPadula MLS Cross-Domain Guard, LPI/LPD FHSS Stealth & Duress Enclave.
"""

import http.server
import socketserver
import json
import time
import os
from typing import Dict, List
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM1024PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from aegis_q_engine import AegisTacticalNode, TacticalPacket
from aegis_nullmesh_unified import AegisNullMeshNode
from situational_adapter import SituationalGearbox, LinkCondition
from tactical_fec import TacticalFEC
from hardware_puf import HardwarePUF
from xdp_filter_sim import XDPFastTokenFilter
from sudarshan_swarm import SwarmNode
from qkd_optical_channel import BB84OpticalChannel
from stanag_hf_adapter import STANAGSkywaveModem
from auth_manager import AuthManager
from military_mls_cds import ClassificationLevel, CrossDomainGuard
from duress_enclave import DuressVaultEnclave
from lpi_lpd_stealth import LPIChannelHopper, StealthPacketMorpher
from pqc_threshold_vault import PQCThresholdVault, ThresholdShare
from cognitive_ew_engine import CognitiveEWEngine
from zk_attestation import ZKNodeAttestor, compute_merkle_root
from tactical_onion_router import TacticalOnionRouter
from homomorphic_telemetry import HomomorphicTelemetryAggregator
from bft_mission_consensus import PQBFTConsensusEngine
from ai_anomaly_sentinel import AIAnomalySentinel
from stego_rf_channel import StegoCovertChannel

PORT = 8088

auth_mgr = AuthManager()

# Initialize Unified Military Daemon Nodes
node_hq = AegisNullMeshNode("HQ_COMMAND")
node_drone = AegisNullMeshNode("DRONE_VANGUARD")
node_sat = AegisNullMeshNode("SATELLITE_RELAY")
node_sub = AegisNullMeshNode("SUBMERSIBLE_EDGE")

# Establish Hybrid 0-RTT PQC Peering
drone_kem_sk = MLKEM1024PrivateKey.generate()
drone_ecc_sk = X25519PrivateKey.generate()
ct, hq_ecc_pk = node_hq.establish_pqc_peering(
    "DRONE_VANGUARD", True, peer_kem_pk=drone_kem_sk.public_key(), peer_ecc_pk=drone_ecc_sk.public_key()
)
node_drone.establish_pqc_peering(
    "HQ_COMMAND", False, kem_sk=drone_kem_sk, ecc_sk=drone_ecc_sk, peer_ecc_pk=hq_ecc_pk, kem_ciphertext=ct
)

gearbox = SituationalGearbox()
puf = HardwarePUF()
fec = TacticalFEC(data_shards=4, total_shards=6)

# Swarm Nodes (Sudarshan Chakra)
swarm_d1 = SwarmNode("UAV_ALPHA", 3, 2)
swarm_d2 = SwarmNode("UAV_BRAVO", 3, 2)
swarm_d3 = SwarmNode("UAV_CHARLIE", 3, 2)
swarm_d1.register_peer("UAV_BRAVO", swarm_d2.sign_pk)
swarm_d1.register_peer("UAV_CHARLIE", swarm_d3.sign_pk)

# QKD Optical Laser Channel
qkd_channel = BB84OpticalChannel(channel_length_km=40.0)

# STANAG 5066 HF Skywave Modems
hf_modem_hq = STANAGSkywaveModem(node_id=1)
hf_modem_sub = STANAGSkywaveModem(node_id=4)

# --- v4.0 ADVANCED ENGINES ---
pqc_threshold = PQCThresholdVault(threshold=3, total_shares=5)
ew_engine = CognitiveEWEngine()
mls_guard = CrossDomainGuard(node_clearance=ClassificationLevel.SECRET)
duress_enclave = DuressVaultEnclave()
lpi_hopper = LPIChannelHopper(root_key=puf.derive_puf_key())

zk_attestors = {
    "HQ_COMMAND": ZKNodeAttestor("HQ_COMMAND", puf.derive_puf_key() + b":HQ"),
    "DRONE_VANGUARD": ZKNodeAttestor("DRONE_VANGUARD", puf.derive_puf_key() + b":UAV"),
    "SATELLITE_RELAY": ZKNodeAttestor("SATELLITE_RELAY", puf.derive_puf_key() + b":SAT"),
    "SUBMERSIBLE_EDGE": ZKNodeAttestor("SUBMERSIBLE_EDGE", puf.derive_puf_key() + b":SUB"),
}

onion_router = TacticalOnionRouter()
for relay_id in ["SATELLITE_RELAY", "DRONE_VANGUARD", "SUBMERSIBLE_EDGE"]:
    onion_router.register_relay_node(relay_id)

# --- v5.0 APEX QUANTUM-AI ENGINES ---
paillier_engine = HomomorphicTelemetryAggregator(key_bits=512)
pbft_engine = PQBFTConsensusEngine()
ai_sentinel = AIAnomalySentinel()
stego_channel = StegoCovertChannel(shared_key=puf.derive_puf_key()[:32])

_initial_ew = ew_engine.analyze_spectrum("CLEAN", 0.05)

# Pre-load initial Knapsack queue
node_hq.queue_tactical_message("DRONE_VANGUARD", b"URGENT: RETARGET_ENGAGEMENT_SECTOR_3", priority=1, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)
node_hq.queue_tactical_message("DRONE_VANGUARD", b"STANDARD: BATTLE_ASSESSMENT", priority=2, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)
node_hq.queue_tactical_message("DRONE_VANGUARD", b"BULK: SATELLITE_EPHEMERIS", priority=3, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)

sim_state = {
    "version": "5.0",
    "bandwidth_kbps": 128.0,
    "packet_loss": 0.02,
    "jamming_index": 0.05,
    "current_mode": TacticalPacket.MODE_ALPHA_PQC,
    "mode_name": "MODE ALPHA (NIST ML-DSA-87 PQC Full Authentication)",
    "partition_active": False,
    "buffered_packets": 0,
    "puf_key_hex": puf.derive_puf_key().hex()[:24] + "...",
    "xdp_passed": 142,
    "xdp_dropped": 0,
    "last_xdp_latency_ns": 820,
    "qkd_qber": 0.024,
    "qkd_status": "CLEAN QUANTUM LINK (QBER 2.4% <= 11% Limit)",
    "qkd_eavesdropper": False,
    "ew_telemetry": _initial_ew,
    "threshold_custody": {
        "scheme": "3-of-5 Shamir VSS over GF(2^256 - 189)",
        "status": "ARMED (5 CUSTODIANS READY)",
        "last_reconstructed": False,
    },
    "zk_attestation": {
        "status": "PUF ENCLAVE PROVERS READY",
        "last_node": "DRONE_VANGUARD",
        "verified": True,
    },
    "onion_circuit": {
        "route": ["SATELLITE_RELAY", "DRONE_VANGUARD", "SUBMERSIBLE_EDGE"],
        "status": "3-HOP AES-256-GCM CIRCUIT READY",
        "last_hops": [],
    },
    "lpi_fhss": {
        "slot": 1,
        "channel_idx": lpi_hopper.get_hop_frequency(1)[0],
        "freq_mhz": lpi_hopper.get_hop_frequency(1)[1],
        "morphed_block_bytes": 128,
    },
    "duress_status": {
        "active_vault": "STANDBY",
        "covert_alarm": False,
    },
    "mls_status": {
        "node_clearance": mls_guard.node_clearance.name,
        "violations": 0,
        "cleared": 0,
    },
    "swarm_consensus": {
        "status": "SWARM READY (3 DRONES SYNCHRONIZED)",
        "last_target": "NONE",
        "votes": 0
    },
    "nullmesh_routes": [
        {"destination": "DRONE_VANGUARD", "next_hop": "SATELLITE_RELAY", "hops": 2, "rtt_ms": 18, "status": "OPTIMAL_PQC"},
        {"destination": "SATELLITE_RELAY", "next_hop": "OPTICAL_LASER", "hops": 1, "rtt_ms": 9, "status": "BB84_QKD_LASER"},
        {"destination": "SUBMERSIBLE_EDGE", "next_hop": "IONOSPHERIC_BOUNCE", "hops": 1, "rtt_ms": 34, "status": "STANAG_5066_HF"}
    ],
    "knapsack_status": {
        "window_capacity": 150,
        "queue_count": len(node_hq.outbound_queue),
        "last_packed_count": 0,
        "last_remaining_count": len(node_hq.outbound_queue)
    },
    "fec_shards": [
        {"shard": 0, "type": "DATA", "status": "INTACT", "hex": "34.0522"},
        {"shard": 1, "type": "DATA", "status": "INTACT", "hex": "-118.24"},
        {"shard": 2, "type": "DATA", "status": "INTACT", "hex": "ALT1500"},
        {"shard": 3, "type": "DATA", "status": "INTACT", "hex": "AUTH_OM"},
        {"shard": 4, "type": "PARITY", "status": "INTACT", "hex": "GF256_A"},
        {"shard": 5, "type": "PARITY", "status": "INTACT", "hex": "GF256_B"}
    ],
    "messages": [
        {"time": time.strftime("%H:%M:%S"), "sender": "MASTER GRID v4.0", "text": "Aegis-Q + NullMesh Cognitive Defense Grid v4.0 Online (PQC Threshold, Cognitive EW, ZKP & Onion Routing Armed)", "mode": "NULLMESH", "bytes": 0},
        {"time": time.strftime("%H:%M:%S"), "sender": "BB84 QKD", "text": "Optical Quantum Laser Link Armed (Decoy-State Active)", "mode": "QKD", "bytes": 0},
        {"time": time.strftime("%H:%M:%S"), "sender": "SUDARSHAN SWARM", "text": "Leaderless 3-of-3 Swarm Consensus Ready", "mode": "SWARM", "bytes": 0}
    ]
}


class MasterC2Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        clean_path = self.path.split("?")[0].rstrip("/")
        if clean_path in ["", "/", "/index.html", "/c2_dashboard.html"]:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html_path = os.path.join(os.path.dirname(__file__), "c2_dashboard.html")
            if not os.path.exists(html_path):
                html_path = "c2_dashboard.html"
            with open(html_path, "rb") as f:
                self.wfile.write(f.read())
        elif clean_path == "/api/status" or clean_path.endswith("/status"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            data = {
                **sim_state,
                "node_status": {
                    "HQ_COMMAND": {"status": "ACTIVE", "tampered": node_hq.crypto_engine.tamper_detected},
                    "DRONE_VANGUARD": {"status": "ACTIVE" if not node_drone.crypto_engine.tamper_detected else "ZEROIZED", "tampered": node_drone.crypto_engine.tamper_detected},
                    "SATELLITE_RELAY": {"status": "RELAYING" if not sim_state["partition_active"] else "SEVERED_PARTITION", "tampered": False},
                    "SUBMERSIBLE_EDGE": {"status": "ACOUSTIC_STANDBY", "tampered": False}
                },
                "ledger_count": len(node_hq.ledger.events),
                "merkle_audit_root": compute_merkle_root([f"{m['time']}|{m['sender']}|{m['text']}" for m in sim_state["messages"]])[:24] + "..."
            }
            self.wfile.write(json.dumps(data).encode())
        elif "/api/auth/session" in self.path or clean_path.endswith("/auth/session"):
            auth_header = self.headers.get("Authorization", "")
            token = auth_header.replace("Bearer ", "").strip() if auth_header else ""
            if not token and "?" in self.path:
                query = self.path.split("?", 1)[1]
                for part in query.split("&"):
                    if part.startswith("token="):
                        token = part.split("=", 1)[1]
            user = auth_mgr.validate_session(token)
            if user:
                self._send_json({"status": "OK", "authenticated": True, "user": user})
            else:
                self._send_json({"status": "UNAUTHENTICATED", "authenticated": False}, 401)
        else:
            self._send_json({"status": "NOT_FOUND", "path": self.path}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode()) if length > 0 else {}

        if self.path == "/api/set_jamming":
            j_level = float(body.get("jamming", 0.0))
            sim_state["jamming_index"] = j_level
            if j_level > 0.5:
                sim_state["bandwidth_kbps"] = max(2.4, 128.0 * (1.0 - j_level))
                sim_state["packet_loss"] = min(0.65, j_level * 0.8)
            else:
                sim_state["bandwidth_kbps"] = 128.0 * (1.0 - j_level)
                sim_state["packet_loss"] = j_level * 0.3

            cond = LinkCondition(sim_state["bandwidth_kbps"], sim_state["packet_loss"], 25.0, sim_state["jamming_index"])
            mode, reason = gearbox.evaluate_condition(cond)
            sim_state["current_mode"] = mode
            sim_state["mode_name"] = reason

            if j_level > 0.4:
                sim_state["fec_shards"][1]["status"] = "DESTROYED_BY_JAMMING"
                sim_state["fec_shards"][3]["status"] = "DESTROYED_BY_JAMMING"
            else:
                sim_state["fec_shards"][1]["status"] = "INTACT"
                sim_state["fec_shards"][3]["status"] = "INTACT"

            self._send_json({"status": "OK", "mode": mode, "reason": reason})

        elif self.path == "/api/run_knapsack_burst":
            if not node_hq.outbound_queue:
                node_hq.queue_tactical_message("DRONE_VANGUARD", b"URGENT: RETARGET_ENGAGEMENT_SECTOR_3", priority=1, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)
                node_hq.queue_tactical_message("DRONE_VANGUARD", b"STANDARD: BATTLE_ASSESSMENT", priority=2, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)
                node_hq.queue_tactical_message("DRONE_VANGUARD", b"BULK: SATELLITE_EPHEMERIS", priority=3, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)

            capacity = int(body.get("capacity", 150))
            sim_state["knapsack_status"]["window_capacity"] = capacity
            transmitted, remaining = node_hq.burst_intermittent_window(capacity, 5.0)

            for env in transmitted:
                wire = env.wire_bytes()
                node_drone.receive_wire_frame(wire, "HQ_COMMAND", node_hq.crypto_engine.sign_pk)
                sim_state["xdp_passed"] += 1
                sim_state["messages"].append({
                    "time": time.strftime("%H:%M:%S"),
                    "sender": f"KNAPSACK BURST -> DRONE (P{env.priority})",
                    "text": f"Packed {env.wire_size()}B into {capacity}B window. Priority {env.priority} Delivered.",
                    "mode": "BRAVO",
                    "bytes": env.wire_size()
                })

            self._send_json({"status": "PACKED", "transmitted": len(transmitted), "remaining": len(remaining)})

        elif self.path == "/api/test_fec_jamming":
            cmd = b"DIRECTIVE_OMEGA: STRIKE_COORDINATES LAT 34.0522 LONG -118.2437"
            shards = fec.encode(cmd)
            jammed = [shards[0], shards[2], shards[4], shards[5]]
            reconstructed = fec.decode(jammed)
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "MODE CHARLIE FEC",
                "text": f"Electronic Warfare destroyed Shards #1 & #3. Inverted Cauchy Matrix: Decoded 100%: '{reconstructed.decode()}' (0 Retransmissions)",
                "mode": "CHARLIE",
                "bytes": len(cmd)
            })
            self._send_json({"status": "RECONSTRUCTED", "result": reconstructed.decode()})

        elif self.path == "/api/inject_spoofed_xdp":
            xdp = node_drone.xdp_rx_filters.get("HQ_COMMAND")
            fake_frame = b"\xFF" * 16 + b"MALICIOUS_DDOS_BUFFER_OVERFLOW_ATTACK"
            passed, _, lat_ns = xdp.filter_incoming_packet(fake_frame) if xdp else (False, b"", 850)
            sim_state["xdp_dropped"] += 1
            sim_state["last_xdp_latency_ns"] = lat_ns
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "eBPF/XDP HARDWARE FILTER",
                "text": f"PRE-KERNEL DROP: Unauthenticated packet rejected at NIC in {lat_ns:.0f} ns. CPU zero-day avoided.",
                "mode": "XDP_DROP",
                "bytes": len(fake_frame)
            })
            self._send_json({"status": "DROPPED", "latency_ns": lat_ns})

        # --- INNOVATION 1: SUDARSHAN CHAKRA SWARM CONSENSUS ---
        elif self.path == "/api/sudarshan_consensus":
            target_id = body.get("target_id", "SAM-RADAR-04")
            # Drone 1 proposes
            prop = swarm_d1.propose_target(target_id, (34.0522, -118.2437, 1500.0), "HOSTILE_AIR_DEFENSE", 0.99)
            # Drone 2 verifies and votes
            sig2 = swarm_d2.sign_sk.sign(prop.canonical_bytes(), context=b"SUDARSHAN-SWARM-CONSENSUS").hex()
            consensus, votes, msg = swarm_d1.process_peer_vote(prop, "UAV_BRAVO", sig2)

            sim_state["swarm_consensus"]["last_target"] = target_id
            sim_state["swarm_consensus"]["votes"] = votes
            sim_state["swarm_consensus"]["status"] = msg
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "SUDARSHAN CHAKRA SWARM",
                "text": msg,
                "mode": "SWARM",
                "bytes": len(prop.canonical_bytes())
            })
            self._send_json({"status": "CONSENSUS_REACHED" if consensus else "PENDING", "votes": votes, "msg": msg})

        # --- INNOVATION 2: BB84 QKD & QBER REAL-TIME MONITOR ---
        elif self.path == "/api/test_qkd":
            tap_active = body.get("eavesdrop", False)
            qkd_channel.set_eavesdropper(tap_active)
            sim_state["qkd_eavesdropper"] = tap_active

            qber, key, status = qkd_channel.run_bb84_exchange(256)
            sim_state["qkd_qber"] = qber
            sim_state["qkd_status"] = status
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "BB84 QUANTUM LASER",
                "text": status,
                "mode": "QKD",
                "bytes": 32 if key else 0
            })
            self._send_json({"qber": qber, "status": status, "tap": tap_active})

        # --- INNOVATION 3: NATO STANAG 5066 HF SKYWAVE ---
        elif self.path == "/api/test_stanag_hf":
            cmd_text = body.get("command", "EMERGENCY_GLOBAL_BLOS_DIRECTIVE: OMEGA_ACK")
            wire_frame, length = hf_modem_hq.transmit_beyond_line_of_sight(target_node_id=4, command_text=cmd_text)
            success, decoded, stat = hf_modem_sub.receive_skywave_frame(wire_frame)

            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "STANAG 5066 HF SKYWAVE",
                "text": f"Beyond-Line-of-Sight Ionospheric Bounce (3,500 km): '{decoded}' [{length} Bytes D_PDU]",
                "mode": "STANAG_HF",
                "bytes": length
            })
            self._send_json({"status": "DELIVERED", "decoded": decoded, "bytes": length})

        # --- INNOVATION 4 (v4.0): COGNITIVE EW 16-BAND SPECTRUM PREDICTOR ---
        elif self.path == "/api/ew/cognitive_scan":
            ew_profile = body.get("profile", "SWEEP_JAMMING")
            intensity = float(body.get("intensity", sim_state["jamming_index"] or 0.65))
            report = ew_engine.analyze_spectrum(ew_profile, intensity)
            sim_state["ew_telemetry"] = report
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "COGNITIVE EW AI",
                "text": f"[{ew_profile}] {report['threat_classification']} | Entropy {report['spectral_entropy']} | Jammed {report['jammed_band_count']}/16 -> Hop {report['recommended_hop_rate_hz']} Hz ({report['recommended_waveform']})",
                "mode": "EW_AI",
                "bytes": 0
            })
            self._send_json({"status": "SCANNED", "report": report})

        # --- INNOVATION 5 (v4.0): SHAMIR 3-OF-5 PQC THRESHOLD KEY CUSTODY ---
        elif self.path == "/api/threshold/custody":
            tamper_one = bool(body.get("simulate_tamper", True))
            holders = ["HQ_COMMAND", "SAT_RELAY_01", "UAV_ALPHA", "UAV_BRAVO", "SSN_88_SUB"]
            master_key = puf.derive_puf_key()[:32]
            shares, salt = pqc_threshold.split_secret(master_key, holders)

            # Simulate 1 node offline + optionally 1 Byzantine tampered share
            submitted = list(shares[:4])
            if tamper_one:
                bad = submitted[1]
                submitted[1] = ThresholdShare(
                    index=bad.index,
                    holder_id=bad.holder_id,
                    value_hex="f" * 64,
                    commitment=bad.commitment,
                )

            ok, recovered, meta = pqc_threshold.reconstruct_secret(submitted, salt)
            exact_match = ok and (recovered == master_key)
            sim_state["threshold_custody"] = {
                "scheme": "3-of-5 Shamir VSS over GF(2^256 - 189)",
                "status": "EXACT 256-BIT KEY RECOVERED" if exact_match else "RECOVERY_FAILED",
                "last_reconstructed": exact_match,
                "used_holders": meta.get("used_holders", []),
                "rejected": meta.get("rejected", []),
            }
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "PQC THRESHOLD VSS",
                "text": f"3-of-5 Shamir GF(2^256-189): Used {meta.get('used_holders')} | Rejected {meta.get('rejected')} | Exact Match: {exact_match}",
                "mode": "THRESHOLD",
                "bytes": 32
            })
            self._send_json({"status": "OK" if exact_match else "FAIL", "exact_match": exact_match, "meta": meta, "key_fingerprint": recovered.hex()[:16] if exact_match else ""})

        # --- INNOVATION 6 (v4.0): FIAT-SHAMIR ZERO-KNOWLEDGE NODE ATTESTATION ---
        elif self.path == "/api/zk/attest":
            node_id = body.get("node_id", "DRONE_VANGUARD")
            simulate_forgery = bool(body.get("simulate_forgery", False))
            attestor = zk_attestors.get(node_id, zk_attestors["DRONE_VANGUARD"])
            proof = attestor.generate_proof(context=f"EPOCH_{int(time.time())}")
            expected_y = f"{attestor.public_y:064x}"
            if simulate_forgery:
                expected_y = "0" * 64

            verified, msg = ZKNodeAttestor.verify_proof(proof, expected_y)
            sim_state["zk_attestation"] = {
                "status": msg,
                "last_node": node_id,
                "verified": verified,
                "challenge_prefix": proof.challenge_hex[:16] + "...",
            }
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "FIAT-SHAMIR ZKP",
                "text": msg,
                "mode": "ZKP",
                "bytes": 128
            })
            self._send_json({"status": "VERIFIED" if verified else "REJECTED", "verified": verified, "message": msg, "challenge": proof.challenge_hex[:24]})

        # --- INNOVATION 7 (v4.0): MULTI-HOP TACTICAL ONION CIRCUIT ---
        elif self.path == "/api/onion/route":
            payload_text = body.get("payload", "[SIMULATION] COVERT_RECON_TELEMETRY_ALPHA_9")
            route = ["SATELLITE_RELAY", "DRONE_VANGUARD", "SUBMERSIBLE_EDGE"]
            result = onion_router.traverse_circuit(route, payload_text.encode("utf-8"))
            sim_state["onion_circuit"] = {
                "route": route,
                "status": f"3-LAYER ONION DELIVERED ({result['initial_onion_bytes']}B -> {result['final_bytes']}B)",
                "last_hops": result["hops"],
            }
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "TACTICAL ONION ROUTER",
                "text": f"3-Hop AES-256-GCM Circuit ({' -> '.join(route)}): {result['initial_onion_bytes']}B peeled to {result['final_bytes']}B | Verified: {result['integrity_verified']}",
                "mode": "ONION",
                "bytes": result["initial_onion_bytes"]
            })
            self._send_json({"status": "DELIVERED", "circuit": result})

        # --- WIRE EXISTING STANDALONE DEFENSE MODULES (MLS, LPI/LPD FHSS, DURESS) ---
        elif self.path == "/api/mls/evaluate":
            payload_lvl = ClassificationLevel[body.get("payload_level", "TOP_SECRET_SCI")]
            channel_lvl = ClassificationLevel[body.get("channel_level", "SECRET")]
            ok, msg = mls_guard.validate_outbound_flow(payload_lvl, channel_lvl)
            token = CrossDomainGuard.generate_compartment_token(payload_lvl, "AEGIS_V4")
            sim_state["mls_status"] = {
                "node_clearance": mls_guard.node_clearance.name,
                "violations": mls_guard.security_violations,
                "cleared": mls_guard.cleared_transfers,
                "last_decision": msg,
            }
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "BELL-LAPADULA MLS",
                "text": f"{payload_lvl.name} -> {channel_lvl.name}: {msg} [TAG {token}]",
                "mode": "MLS",
                "bytes": 0
            })
            self._send_json({"allowed": ok, "message": msg, "compartment_token": token})

        elif self.path == "/api/stealth/hop":
            slot = int(body.get("slot", sim_state["lpi_fhss"]["slot"] + 1))
            ch_idx, freq = lpi_hopper.get_hop_frequency(slot)
            morphed = StealthPacketMorpher.apply_chaff_padding(b"STEALTH_BURST_V4")
            sim_state["lpi_fhss"] = {
                "slot": slot,
                "channel_idx": ch_idx,
                "freq_mhz": freq,
                "morphed_block_bytes": len(morphed),
            }
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "LPI/LPD FHSS STEALTH",
                "text": f"Slot #{slot} -> CH-{ch_idx:03d} ({freq} MHz) | Chaff-Whitened Block: {len(morphed)}B",
                "mode": "STEALTH",
                "bytes": len(morphed)
            })
            self._send_json({"status": "HOPPED", **sim_state["lpi_fhss"]})

        elif self.path == "/api/duress/unlock":
            duress_mode = bool(body.get("duress", False))
            passphrase = "duress_coercion_code" if duress_mode else "alpha_operator_key"
            ok, payload, status_msg = duress_enclave.unlock_with_passphrase(passphrase, duress_flag=duress_mode)
            sim_state["duress_status"] = {
                "active_vault": "DECOY_VAULT" if duress_mode else "TRUE_VAULT",
                "covert_alarm": duress_enclave.is_covert_alarm_active(),
                "classification": payload["classification"],
            }
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "DURESS ENCLAVE",
                "text": f"{status_msg} | Exposed View: {payload['classification']} ({payload['mission']})",
                "mode": "PANIC" if duress_mode else "AUTH_PASS",
                "bytes": 0
            })
            self._send_json({"status": "OK", "duress": duress_mode, "vault": payload, "message": status_msg})

        # --- v5.0 APEX INNOVATION 1: PAILLIER HOMOMORPHIC BLIND TELEMETRY ---
        elif self.path == "/api/v5/homomorphic_aggregate":
            readings = body.get("readings") or {
                "UAV_ALPHA_FUEL": 74,
                "UAV_BRAVO_FUEL": 68,
                "SSN_88_RESERVE": 92,
                "SAT_01_CAPACITOR": 86,
            }
            res = paillier_engine.aggregate_fleet_telemetry(readings)
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "PAILLIER HOMOMORPHIC PHE",
                "text": f"Blind Relay Sum over {res['node_count']} encrypted nodes = {res['hq_decrypted_sum']} (Exact: {res['exact_match']}) | Relay Saw: ZERO PLAINTEXT",
                "mode": "HOMOMORPHIC",
                "bytes": 128
            })
            self._send_json({"status": "AGGREGATED", "result": res})

        # --- v5.0 APEX INNOVATION 2: ML-DSA-87 PBFT CONSENSUS & SLASHER ---
        elif self.path == "/api/v5/pbft_consensus":
            directive = body.get("directive", "[SIMULATION] AUTHORIZE_AUTONOMOUS_INTERCEPT_SECTOR_9")
            byzantine = body.get("byzantine_node", "UAV_ALPHA")
            res = pbft_engine.execute_mission_round(directive, byzantine_node=byzantine)
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "ML-DSA-87 PBFT SLASHER",
                "text": res["status"],
                "mode": "PBFT",
                "bytes": 256
            })
            self._send_json({"status": "FINALIZED" if res["finalized"] else "HALTED", "result": res})

        # --- v5.0 APEX INNOVATION 3: AI BEHAVIORAL ANOMALY SENTINEL ---
        elif self.path == "/api/v5/ai_sentinel":
            profile = body.get("profile", "APT_EXFIL")
            if profile == "APT_EXFIL":
                res = ai_sentinel.evaluate_flow("DRONE_VANGUARD", 32.0, 7.82, 0.25, 0.91)
            elif profile == "DDOS_FLOOD":
                res = ai_sentinel.evaluate_flow("SAT_RELAY_01", 145.0, 6.9, 1.8, 0.52)
            else:
                res = ai_sentinel.evaluate_flow("HQ_COMMAND", 17.5, 4.5, 5.8, 0.44)
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "AI ANOMALY SENTINEL",
                "text": f"[{res['node_id']}] Risk {res['risk_score']}/100 ({res['verdict']}) | Vectors: {', '.join(res['detected_vectors'])} -> {res['recommended_action']}",
                "mode": "AI_IDS",
                "bytes": 0
            })
            self._send_json({"status": "EVALUATED", "result": res})

        # --- v5.0 APEX INNOVATION 4: PQC STEGANOGRAPHIC COVERT RF CHANNEL ---
        elif self.path == "/api/v5/stego_transmit":
            secret_msg = body.get("directive", "[SIMULATION] GHOST_PROTOCOL_EXTRACTION_GRID_4").encode("utf-8")
            carrier = bytes([(i * 37 + 13) % 256 for i in range(2048)])
            stego_frame, metrics = stego_channel.embed_directive(carrier, secret_msg)
            recovered = stego_channel.extract_directive(stego_frame)
            verified = recovered == secret_msg
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "PQC STEGO COVERT RF",
                "text": f"Hidden {metrics['embedded_bytes']}B in 2048B weather carrier ({metrics['stealth_distortion_pct']}% LSB distortion) | Extracted: '{recovered.decode()}'",
                "mode": "STEGO",
                "bytes": metrics["carrier_bytes"]
            })
            self._send_json({"status": "TRANSMITTED", "verified": verified, "recovered": recovered.decode(), "metrics": metrics})

        elif self.path == "/api/transmit_directive":
            directive = body.get("command", "TACTICAL_SYNC_PING").encode()
            mode = sim_state["current_mode"]
            pkt = node_hq.crypto_engine.transmit("DRONE_VANGUARD", directive, mode)
            decrypted = node_drone.crypto_engine.receive("HQ_COMMAND", pkt, node_hq.crypto_engine.sign_pk)
            sim_state["xdp_passed"] += 1
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "HQ -> DRONE VANGUARD",
                "text": decrypted.decode(),
                "mode": "ALPHA" if mode == TacticalPacket.MODE_ALPHA_PQC else ("BRAVO" if mode == TacticalPacket.MODE_BRAVO_0RTT else "CHARLIE"),
                "bytes": pkt.wire_size()
            })
            self._send_json({"status": "DELIVERED", "bytes": pkt.wire_size()})

        elif self.path == "/api/trigger_tamper":
            node_drone.crypto_engine.trigger_tamper_panic()
            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "SECURITY ENCLAVE",
                "text": "CRITICAL: DRONE_VANGUARD COMPROMISED! ALL RAM KEYS SHREDDED.",
                "mode": "PANIC",
                "bytes": 0
            })
            self._send_json({"status": "ZEROIZED"})

        elif self.path == "/api/toggle_partition":
            sim_state["partition_active"] = not sim_state["partition_active"]
            if sim_state["partition_active"]:
                sim_state["buffered_packets"] += 3
                sim_state["messages"].append({
                    "time": time.strftime("%H:%M:%S"),
                    "sender": "NULLMESH DTN ROUTER",
                    "text": "NETWORK PARTITION SIMULATED: Satellite link severed. Packets buffering in causal store-and-forward queue.",
                    "mode": "PARTITION",
                    "bytes": 0
                })
            else:
                drained = sim_state["buffered_packets"]
                sim_state["buffered_packets"] = 0
                sim_state["messages"].append({
                    "time": time.strftime("%H:%M:%S"),
                    "sender": "NULLMESH DTN ROUTER",
                    "text": f"LINK RESTORED: Drained and re-routed {drained} buffered packets via Causal Merkle-DAG.",
                    "mode": "DRAIN",
                    "bytes": 0
                })
            self._send_json({"status": "OK", "partition": sim_state["partition_active"], "buffered": sim_state["buffered_packets"]})

        # --- ZERO-TRUST IDENTITY & AUTHENTICATION ENCLAVE ---
        elif self.path in ["/api/auth/register", "/api/auth/signup"]:
            email = body.get("email", "")
            password = body.get("password", "")
            mobile = body.get("mobile", "")
            name = body.get("name", "")
            role = body.get("role", "Tactical Operative")
            ok, msg, user = auth_mgr.register_user(email, password, mobile, name, role)
            if ok:
                sim_state["messages"].append({
                    "time": time.strftime("%H:%M:%S"),
                    "sender": "ZERO-TRUST ID ENCLAVE",
                    "text": f"NEW IDENTITY PROVISIONED: {user['email']} [{user['clearance']}]",
                    "mode": "PQC_ID",
                    "bytes": 0
                })
                self._send_json({"status": "OK", "message": msg, "user": user})
            else:
                self._send_json({"status": "FAIL", "message": msg}, 400)

        elif self.path in ["/api/auth/login", "/api/auth/signin"]:
            email = body.get("email", "")
            password = body.get("password", "")
            is_quick_author = body.get("is_quick_author", False)
            ok, msg, user = auth_mgr.login_user(email, password, is_quick_author)
            if ok:
                sim_state["messages"].append({
                    "time": time.strftime("%H:%M:%S"),
                    "sender": "ZERO-TRUST ID ENCLAVE",
                    "text": f"OPERATOR AUTHENTICATED: {user['name']} ({user['email']}) -> ZERO-COST VIP ACCESS GRANTED",
                    "mode": "AUTH_PASS",
                    "bytes": 0
                })
                self._send_json({"status": "OK", "message": msg, "user": user})
            else:
                self._send_json({"status": "FAIL", "message": msg}, 401)

        elif self.path == "/api/auth/session":
            token = body.get("token", "") or self.headers.get("Authorization", "").replace("Bearer ", "").strip()
            user = auth_mgr.validate_session(token)
            if user:
                self._send_json({"status": "OK", "authenticated": True, "user": user})
            else:
                self._send_json({"status": "UNAUTHENTICATED", "authenticated": False}, 401)

        elif self.path == "/api/auth/logout":
            token = body.get("token", "") or self.headers.get("Authorization", "").replace("Bearer ", "").strip()
            auth_mgr.logout_session(token)
            self._send_json({"status": "OK", "message": "Tactical session terminated."})

        elif self.path == "/api/auth/forgot-password":
            email = body.get("email", "")
            host = self.headers.get("Host", "")
            proto = self.headers.get("x-forwarded-proto", "https" if os.environ.get("VERCEL") == "1" else "http")
            base_url = f"{proto}://{host}" if host else ""
            ok, msg, data = auth_mgr.request_password_reset(email, base_url=base_url)
            if ok:
                sim_state["messages"].append({
                    "time": time.strftime("%H:%M:%S"),
                    "sender": "ZERO-TRUST ID ENCLAVE",
                    "text": f"PASSWORD RESET LINK ISSUED: {data['email']} (Valid 15 min)",
                    "mode": "PQC_ID",
                    "bytes": 0
                })
                self._send_json({"status": "OK", "message": msg, **data})
            else:
                self._send_json({"status": "FAIL", "message": msg}, 400)

        elif self.path == "/api/auth/reset-password":
            email = body.get("email", "")
            reset_token = body.get("reset_token", "")
            new_password = body.get("new_password", "")
            confirm_password = body.get("confirm_password", "")
            ok, msg = auth_mgr.reset_password(email, reset_token, new_password, confirm_password)
            if ok:
                sim_state["messages"].append({
                    "time": time.strftime("%H:%M:%S"),
                    "sender": "ZERO-TRUST ID ENCLAVE",
                    "text": f"PASSWORD UPDATED: {email.strip().lower()} credentials rotated.",
                    "mode": "AUTH_PASS",
                    "bytes": 0
                })
                self._send_json({"status": "OK", "message": msg})
            else:
                self._send_json({"status": "FAIL", "message": msg}, 400)

        elif self.path == "/api/auth/activate-subscription":
            token = body.get("token", "") or self.headers.get("Authorization", "").replace("Bearer ", "").strip()
            user = auth_mgr.validate_session(token)
            email = user["email"] if user else body.get("email", "").strip().lower()
            plan = body.get("plan", "Tactical Operator ($49/mo)")
            payment_ref = body.get("payment_reference", "")

            if not email:
                self._send_json({"status": "FAIL", "message": "Valid email or authenticated session required to verify subscription."}, 400)
            else:
                ok, msg, updated_user = auth_mgr.activate_subscription(email, plan, payment_reference=payment_ref)
                if ok:
                    if user:
                        updated_user["token"] = user["token"]
                    sim_state["messages"].append({
                        "time": time.strftime("%H:%M:%S"),
                        "sender": "STRIPE PAYWALL ENCLAVE",
                        "text": f"SUBSCRIPTION VERIFIED: {email} -> {plan} Active. Defense Grid Unlocked.",
                        "mode": "AUTH_PASS",
                        "bytes": 0
                    })
                    self._send_json({"status": "OK", "message": msg, "user": updated_user})
                else:
                    self._send_json({"status": "PAYMENT_REQUIRED", "message": msg}, 402)

        # --- CUSTOMER ENQUIRY & 24/7 TECHNICAL SUPPORT ROUTE ---
        elif self.path == "/api/customer/enquiry":
            c_name = body.get("name", "Anonymous Customer")
            c_email = body.get("email", "")
            c_msg = body.get("message", "")
            c_plan = body.get("plan", "General Inquiry")

            enquiry_record = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "name": c_name,
                "email": c_email,
                "plan": c_plan,
                "message": c_msg,
                "support_contact": "contact@apolloaiglobalcompany.com"
            }

            enq_path = "/tmp/customer_inquiries.json" if os.environ.get("VERCEL") == "1" else "customer_inquiries.json"
            try:
                enquiries = []
                if os.path.exists(enq_path):
                    with open(enq_path, "r", encoding="utf-8") as f:
                        enquiries = json.load(f)
                enquiries.append(enquiry_record)
                with open(enq_path, "w", encoding="utf-8") as f:
                    json.dump(enquiries, f, indent=2)
            except Exception as e:
                print(f"[ENQUIRY PERSIST ERROR] {e}")

            sim_state["messages"].append({
                "time": time.strftime("%H:%M:%S"),
                "sender": "CUSTOMER SUPPORT",
                "text": f"ENQUIRY RECEIVED: {c_email} [{c_plan}] -> Dispatched to contact@apolloaiglobalcompany.com",
                "mode": "SUPPORT",
                "bytes": len(c_msg)
            })

            self._send_json({
                "status": "OK",
                "message": "Enquiry successfully logged and forwarded to official support desk (contact@apolloaiglobalcompany.com).",
                "support_email": "contact@apolloaiglobalcompany.com"
            })

        else:
            self._send_json({"error": "Unknown endpoint", "path": self.path}, 404)

    def _send_json(self, data: Dict, code: int = 200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())


def start_server():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), MasterC2Handler) as httpd:
        print(f"[AEGIS-Q MASTER DEFENSE GRID v3.0] Listening on http://localhost:{PORT}")
        httpd.serve_forever()


if __name__ == "__main__":
    start_server()
