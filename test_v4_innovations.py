"""
Comprehensive v4.0 Test Suite for Aegis-Q Tactical Mesh:
1. Shamir 3-of-5 PQC Threshold Custody over GF(2^256 - 189) + Byzantine tamper detection.
2. Cognitive EW 16-Band Spectrum Predictor & Counter-EW Mitigation Planner.
3. Fiat-Shamir Schnorr Zero-Knowledge Node Attestation & Merkle Audit Root.
4. Multi-Hop Nested AES-256-GCM Tactical Onion Router.
5. Live C2 HTTP Server v4.0 Endpoint Integration Verification.
"""

import io
import json
import os

import pytest

from pqc_threshold_vault import PQCThresholdVault, ThresholdShare
from cognitive_ew_engine import CognitiveEWEngine
from zk_attestation import ZKNodeAttestor, compute_merkle_root
from tactical_onion_router import TacticalOnionRouter
from c2_server import MasterC2Handler


def test_pqc_threshold_split_verify_and_tamper_detection():
    vault = PQCThresholdVault(threshold=3, total_shares=5)
    secret = os.urandom(32)
    holders = ["HQ", "SAT", "UAV1", "UAV2", "SUB"]

    shares, salt = vault.split_secret(secret, holders)
    assert len(shares) == 5
    assert all(vault.verify_share(s, salt) for s in shares)

    # Reconstruct from any 3 honest shares
    ok, recovered, meta = vault.reconstruct_secret([shares[0], shares[2], shares[4]], salt)
    assert ok is True
    assert recovered == secret
    assert meta["status"] == "THRESHOLD_RECONSTRUCTION_VERIFIED"

    # Inject 1 tampered share + 3 honest shares -> tampered share rejected, exact secret still recovered
    tampered = ThresholdShare(
        index=shares[1].index,
        holder_id=shares[1].holder_id,
        value_hex="0" * 64,
        commitment=shares[1].commitment,
    )
    ok2, recovered2, meta2 = vault.reconstruct_secret([shares[0], tampered, shares[2], shares[3]], salt)
    assert ok2 is True
    assert recovered2 == secret
    assert any("TAMPERED" in r for r in meta2["rejected"])

    # Fewer than threshold honest shares -> must fail
    ok3, _, meta3 = vault.reconstruct_secret([shares[0], tampered, shares[2]], salt)
    assert ok3 is False
    assert meta3["status"] == "INSUFFICIENT_VERIFIED_SHARES"


def test_cognitive_ew_engine_profiles():
    ew = CognitiveEWEngine()

    clean = ew.analyze_spectrum("CLEAN", 0.05)
    assert len(clean["spectrum"]) == 16
    assert clean["jammed_band_count"] == 0
    assert clean["threat_classification"] == "SPECTRUM_DOMINANCE_CLEAR"

    barrage = ew.analyze_spectrum("BARRAGE_JAMMING", 0.85)
    assert barrage["jammed_band_count"] >= 10
    assert barrage["recommended_hop_rate_hz"] == 2500
    assert barrage["threat_classification"] == "CRITICAL_BARRAGE_EW"
    # Optical FSO remains clear under RF barrage jamming
    optical = [b for b in barrage["spectrum"] if b["band"] == "OPTICAL-FSO-QKD"][0]
    assert optical["status"] == "CLEAR"

    sweep = ew.analyze_spectrum("SWEEP_JAMMING", 0.75)
    assert sweep["jammed_band_count"] >= 5


def test_zk_node_attestation_and_merkle_root():
    puf_secret = os.urandom(32)
    attestor = ZKNodeAttestor("DRONE_VANGUARD", puf_secret)
    proof = attestor.generate_proof(context="MISSION_EPOCH_42")

    expected_y = f"{attestor.public_y:064x}"
    ok, msg = ZKNodeAttestor.verify_proof(proof, expected_y)
    assert ok is True
    assert "VERIFIED" in msg

    # Wrong public key must fail
    ok_bad, _ = ZKNodeAttestor.verify_proof(proof, "1" * 64)
    assert ok_bad is False

    # Merkle root determinism & tamper sensitivity
    r1 = compute_merkle_root(["evt1", "evt2", "evt3"])
    r2 = compute_merkle_root(["evt1", "evt2", "evt3"])
    r3 = compute_merkle_root(["evt1", "evt2_TAMPERED", "evt3"])
    assert r1 == r2
    assert r1 != r3
    assert len(r1) == 64


def test_tactical_onion_router_multi_hop():
    router = TacticalOnionRouter()
    route = ["SATELLITE_RELAY", "DRONE_VANGUARD", "SUBMERSIBLE_EDGE"]
    for node in route:
        router.register_relay_node(node)

    payload = b"COVERT_RECON_PAYLOAD_V4"
    result = router.traverse_circuit(route, payload)
    assert result["integrity_verified"] is True
    assert result["final_payload"] == payload.decode()
    assert len(result["hops"]) == 3
    # Each hop peels a layer so size strictly decreases
    assert result["hops"][0]["in_bytes"] > result["hops"][1]["in_bytes"] > result["hops"][2]["in_bytes"] > result["final_bytes"]


def _invoke_handler(method: str, path: str, payload: dict = None):
    body_bytes = json.dumps(payload).encode("utf-8") if payload is not None else b""
    h = MasterC2Handler.__new__(MasterC2Handler)
    h.path = path
    h.headers = {"Content-Length": str(len(body_bytes))}
    h.rfile = io.BytesIO(body_bytes)
    h.wfile = io.BytesIO()
    status_holder = {"code": 200}

    def fake_send_response(code, message=None):
        status_holder["code"] = code

    h.send_response = fake_send_response
    h.send_header = lambda k, v: None
    h.end_headers = lambda: None

    if method == "GET":
        h.do_GET()
    else:
        h.do_POST()

    return status_holder["code"], json.loads(h.wfile.getvalue().decode("utf-8"))


def test_c2_server_v4_live_endpoints():
    # 1. Status check includes v4.0 telemetry + Merkle root
    code, st = _invoke_handler("GET", "/api/status")
    assert code == 200
    assert st["version"] in ("4.0", "5.0")
    assert "merkle_audit_root" in st
    assert "ew_telemetry" in st

    # 2. Cognitive EW scan
    code, ew_res = _invoke_handler("POST", "/api/ew/cognitive_scan", {"profile": "SWEEP_JAMMING", "intensity": 0.8})
    assert code == 200 and ew_res["status"] == "SCANNED"

    # 3. Shamir 3-of-5 Threshold Custody
    code, th_res = _invoke_handler("POST", "/api/threshold/custody", {"simulate_tamper": True})
    assert code == 200 and th_res["exact_match"] is True

    # 4. Fiat-Shamir ZKP Attestation
    code, zk_res = _invoke_handler("POST", "/api/zk/attest", {"node_id": "DRONE_VANGUARD"})
    assert code == 200 and zk_res["verified"] is True

    # 5. Tactical Onion Router
    code, on_res = _invoke_handler("POST", "/api/onion/route", {"payload": "[SIMULATION] TEST_ONION"})
    assert code == 200 and on_res["circuit"]["integrity_verified"] is True

    # 6. Bell-LaPadula MLS Guard (No Write Down)
    code, mls_res = _invoke_handler("POST", "/api/mls/evaluate", {"payload_level": "TOP_SECRET_SCI", "channel_level": "SECRET"})
    assert code == 200 and mls_res["allowed"] is False

    # 7. LPI/LPD FHSS Stealth Hop
    code, hop_res = _invoke_handler("POST", "/api/stealth/hop", {})
    assert code == 200 and hop_res["morphed_block_bytes"] == 128

    # 8. Duress Decoy Vault
    code, dur_res = _invoke_handler("POST", "/api/duress/unlock", {"duress": True})
    assert code == 200 and dur_res["vault"]["classification"] == "UNCLASSIFIED"
