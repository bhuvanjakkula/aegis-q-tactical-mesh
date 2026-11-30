"""
Aegis-Q v5.0 Apex Defense Fabric Test Suite:
1. Paillier Additive Homomorphic Telemetry Fusion (Zero-Plaintext Relay Sum).
2. NIST ML-DSA-87 3-Phase PBFT Mission Consensus & Byzantine Equivocation Slasher.
3. Behavioral AI Anomaly & Zero-Day Intrusion Sentinel.
4. PQC Steganographic Spread-Spectrum Covert RF Channel.
5. C2 Server v5.0 Endpoint Verification.
"""

import io
import json
import os

from homomorphic_telemetry import HomomorphicTelemetryAggregator
from bft_mission_consensus import PQBFTConsensusEngine
from ai_anomaly_sentinel import AIAnomalySentinel
from stego_rf_channel import StegoCovertChannel
from c2_server import MasterC2Handler


def _invoke(method: str, path: str, payload: dict = None):
    body = json.dumps(payload).encode("utf-8") if payload is not None else b""
    h = MasterC2Handler.__new__(MasterC2Handler)
    h.path = path
    h.headers = {"Content-Length": str(len(body))}
    h.rfile = io.BytesIO(body)
    h.wfile = io.BytesIO()
    code_box = {"code": 200}
    h.send_response = lambda c, m=None: code_box.__setitem__("code", c)
    h.send_header = lambda k, v: None
    h.end_headers = lambda: None
    if method == "GET":
        h.do_GET()
    else:
        h.do_POST()
    return code_box["code"], json.loads(h.wfile.getvalue().decode("utf-8"))


def test_paillier_homomorphic_blind_aggregation():
    engine = HomomorphicTelemetryAggregator(key_bits=512)
    readings = {"UAV_1": 42, "UAV_2": 58, "SUB_1": 100, "SAT_1": 25}
    res = engine.aggregate_fleet_telemetry(readings)
    assert res["exact_match"] is True
    assert res["hq_decrypted_sum"] == 225
    assert res["relay_knowledge"] == "ZERO_PLAINTEXT_EXPOSED"


def test_pbft_mldsa87_consensus_and_byzantine_slasher():
    pbft = PQBFTConsensusEngine()

    # Clean round
    clean = pbft.execute_mission_round("RECON_SECTOR_1", byzantine_node=None)
    assert clean["finalized"] is True
    assert len(clean["honest_commits"]) == 4
    assert clean["slashed_byzantine_nodes"] == []

    # Byzantine equivocation round -> 1 node slashed, 3 honest nodes still reach 2f+1 quorum
    attacked = pbft.execute_mission_round("INTERCEPT_SECTOR_9", byzantine_node="UAV_ALPHA")
    assert attacked["finalized"] is True
    assert attacked["slashed_byzantine_nodes"] == ["UAV_ALPHA"]
    assert len(attacked["honest_commits"]) == 3
    assert "UAV_ALPHA" in pbft.quarantined


def test_ai_anomaly_sentinel_detection():
    sentinel = AIAnomalySentinel()

    nominal = sentinel.evaluate_flow("HQ_COMMAND", 18.0, 4.6, 6.0, 0.45)
    assert nominal["verdict"] == "NOMINAL_BEHAVIOR"
    assert nominal["risk_score"] < 20

    apt = sentinel.evaluate_flow("DRONE_VANGUARD", 32.0, 7.85, 0.2, 0.92)
    assert apt["verdict"] == "CRITICAL_INTRUSION_QUARANTINE"
    assert "COVERT_ENCRYPTED_EXFILTRATION" in apt["detected_vectors"]
    assert "PERIODIC_APT_C2_BEACON" in apt["detected_vectors"]

    # Shannon entropy helper sanity check
    assert sentinel.shannon_entropy(b"\x00" * 64) == 0.0
    assert sentinel.shannon_entropy(os.urandom(256)) > 6.5


def test_stego_rf_covert_channel_roundtrip():
    key = os.urandom(32)
    ch = StegoCovertChannel(key)
    carrier = bytes([(i * 19 + 7) % 256 for i in range(2048)])
    secret = b"COVERT_EXTRACTION_VECTOR_ALPHA_5"

    stego, metrics = ch.embed_directive(carrier, secret)
    assert len(stego) == len(carrier)
    assert metrics["stealth_distortion_pct"] < 5.0

    extracted = ch.extract_directive(stego)
    assert extracted == secret


def test_c2_server_v5_endpoints():
    code, st = _invoke("GET", "/api/status")
    assert code == 200 and st["version"] == "5.0"

    code, r1 = _invoke("POST", "/api/v5/homomorphic_aggregate", {})
    assert code == 200 and r1["result"]["exact_match"] is True

    code, r2 = _invoke("POST", "/api/v5/pbft_consensus", {"byzantine_node": "UAV_ALPHA"})
    assert code == 200 and r2["result"]["finalized"] is True and r2["result"]["slashed_byzantine_nodes"] == ["UAV_ALPHA"]

    code, r3 = _invoke("POST", "/api/v5/ai_sentinel", {"profile": "APT_EXFIL"})
    assert code == 200 and r3["result"]["verdict"] == "CRITICAL_INTRUSION_QUARANTINE"

    code, r4 = _invoke("POST", "/api/v5/stego_transmit", {})
    assert code == 200 and r4["verified"] is True


def test_forgot_password_strict_paywall_and_full_ui_audit():
    import re
    from c2_server import auth_mgr

    # 1. Register a brand-new unpaid customer
    test_email = f"customer_{os.urandom(4).hex()}@example.com"
    code, reg = _invoke("POST", "/api/auth/register", {
        "name": "Test Buyer",
        "mobile": "+15550199999",
        "email": test_email,
        "role": "TACTICAL FIELD COMMANDER",
        "password": "OldPassword123",
    })
    assert code == 200
    assert reg["user"]["has_active_subscription"] is False
    assert reg["user"]["payment_exempt"] is False

    # 2. Strict Paywall: attempting to unlock WITHOUT a valid Stripe payment reference MUST be rejected (402)
    code, unpaid = _invoke("POST", "/api/auth/activate-subscription", {
        "email": test_email,
        "plan": "Battlefield Command Grid ($199/mo)",
        "payment_reference": "",
    })
    assert code == 402
    assert unpaid["status"] == "PAYMENT_REQUIRED"

    code, fake_ref = _invoke("POST", "/api/auth/activate-subscription", {
        "email": test_email,
        "plan": "Battlefield Command Grid ($199/mo)",
        "payment_reference": "fake_12345",
    })
    assert code == 402

    # 3. Valid Stripe payment reference unlocks subscription
    code, paid = _invoke("POST", "/api/auth/activate-subscription", {
        "email": test_email,
        "plan": "Battlefield Command Grid ($199/mo)",
        "payment_reference": "cs_live_a1b2c3d4e5f6g7h8i9j0",
    })
    assert code == 200
    assert paid["user"]["has_active_subscription"] is True

    # 4. Forgot Password -> get Update Password Link -> Reset with New Password & Confirm Password
    code, fp = _invoke("POST", "/api/auth/forgot-password", {"email": test_email})
    assert code == 200
    assert "reset_token" in fp
    assert "?reset_token=" in fp["reset_link"]

    # Mismatched confirm password must fail
    code, bad_reset = _invoke("POST", "/api/auth/reset-password", {
        "email": test_email,
        "reset_token": fp["reset_token"],
        "new_password": "NewSecurePassword@2026",
        "confirm_password": "DifferentPassword",
    })
    assert code == 400

    # Valid reset must succeed
    code, ok_reset = _invoke("POST", "/api/auth/reset-password", {
        "email": test_email,
        "reset_token": fp["reset_token"],
        "new_password": "NewSecurePassword@2026",
        "confirm_password": "NewSecurePassword@2026",
    })
    assert code == 200

    # Old password fails, new password succeeds
    code, old_login = _invoke("POST", "/api/auth/login", {"email": test_email, "password": "OldPassword123"})
    assert code == 401
    code, new_login = _invoke("POST", "/api/auth/login", {"email": test_email, "password": "NewSecurePassword@2026"})
    assert code == 200

    # Cleanup test user from users_db
    auth_mgr.users.pop(test_email, None)
    auth_mgr._save_db()

    # 5. Static HTML + Backend full button/API/email/Stripe audit
    html = open("c2_dashboard.html", encoding="utf-8").read()
    idx_html = open("index.html", encoding="utf-8").read()
    srv = open("c2_server.py", encoding="utf-8").read()

    assert html == idx_html, "index.html must match c2_dashboard.html"
    assert "bjtmusic12@gmail.com" not in html
    assert "bjtmusic12@gmail.com" not in srv
    assert "contact@apolloaiglobalcompany.com" in html
    assert "contact@apolloaiglobalcompany.com" in srv
    assert "buy.stripe.com/test_" not in html
    assert "https://buy.stripe.com/8x29AL41g6lTcXl7gi2oE1z" in html
    assert "https://buy.stripe.com/4gM9ALeFU11z5uTasu2oE1y" in html
    assert "https://buy.stripe.com/6oU3cn69o11zaPd8km2oE1x" in html
    assert "btnEnterGuestDemo" not in html

    script_part = html.split("<script>")[1]
    btn_ids = re.findall(r'<button[^>]+id="([^"]+)"', html)
    unwired_btns = [b for b in btn_ids if b not in script_part]
    assert unwired_btns == [], f"Unwired buttons found: {unwired_btns}"

    fetches = sorted(set(re.findall(r"fetch\('(/api/[^']+)'", html)))
    missing_apis = [ep for ep in fetches if ep not in srv]
    assert missing_apis == [], f"Missing backend routes: {missing_apis}"
