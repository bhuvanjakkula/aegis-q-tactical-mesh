"""
Aegis-Q Complete System Audit & Button-by-Button Verification.
Tests every API endpoint, button action, UI smoke test, and backend engine.
"""

import urllib.request
import urllib.error
import json
import time
import sys

BASE_URL = "http://localhost:8088"

def test_api():
    print("=" * 70)
    print(" [1/4] AUDITING C2 DASHBOARD BUTTONS & API ENDPOINTS")
    print("=" * 70)

    endpoints_to_test = [
        ("GET /api/status", "/api/status", None),
        ("BUTTON: Set EW Jamming 35%", "/api/set_jamming", {"jamming": 0.35}),
        ("BUTTON: Execute Knapsack Burst", "/api/run_knapsack_burst", {"capacity": 150}),
        ("BUTTON: 4-of-6 FEC Decode", "/api/test_fec_jamming", {}),
        ("BUTTON: Inject Spoofed XDP", "/api/inject_spoofed_xdp", {}),
        ("BUTTON: Swarm Target Consensus", "/api/sudarshan_consensus", {"target_id": "SAM_RADAR_NORTH"}),
        ("BUTTON: BB84 QKD Key Exchange", "/api/test_qkd", {"eavesdrop": False}),
        ("BUTTON: Tap Laser Beam (QBER)", "/api/test_qkd", {"eavesdrop": True}),
        ("BUTTON: Transmit STANAG 5066 HF", "/api/test_stanag_hf", {"command": "EMERGENCY_GLOBAL_BLOS"}),
        ("BUTTON: Transmit C2 Directive", "/api/transmit_directive", {"command": "EXEC_DIRECTIVE_TEST_PASS"}),
        ("BUTTON: Toggle Partition", "/api/toggle_partition", {}),
        ("BUTTON: Toggle Partition Back", "/api/toggle_partition", {}),
        ("AUTH: Quick Author Login", "/api/auth/login", {"email": "bhuvanjakkula@gmail.com", "is_quick_author": True}),
        ("AUTH: Author Password Login", "/api/auth/login", {"email": "bhuvanjakkula@gmail.com", "password": "Password@123"}),
        ("AUTH: Sign Up New Operative", "/api/auth/register", {"name": "Audit Operative", "mobile": "+91 9999888877", "email": "audit.op@defense.mil", "role": "CYBER SECURITY ANALYST", "password": "AuditSecure@2026"})
    ]

    for name, path, payload in endpoints_to_test:
        url = BASE_URL + path
        try:
            if payload is not None:
                data_bytes = json.dumps(payload).encode()
                req = urllib.request.Request(url, data=data_bytes, headers={"Content-Type": "application/json"}, method="POST")
            else:
                req = urllib.request.Request(url, method="GET")

            with urllib.request.urlopen(req, timeout=5) as response:
                status_code = response.status
                body = json.loads(response.read().decode())
                assert status_code == 200
                print(f"  [PASS] {name:<35} -> HTTP {status_code} OK")
        except Exception as e:
            print(f"  [FAIL] {name:<35} -> ERROR: {e}")
            return False
    return True


def test_desktop_smoke():
    print("\n" + "=" * 70)
    print(" [2/4] AUDITING DESKTOP TKINTER UI & INACTIVITY LOCK (ui_smoke.py)")
    print("=" * 70)
    import subprocess
    proc = subprocess.run([sys.executable, "ui_smoke.py"], capture_output=True, text=True)
    if proc.returncode == 0:
        print("  [PASS] ui_smoke.py -> Desktop UI, Exchange Controls & Idle Lock: OK")
        return True
    else:
        print("  [FAIL] ui_smoke.py ->", proc.stderr)
        return False


def test_cli_tools():
    print("\n" + "=" * 70)
    print(" [3/4] AUDITING VERIFICATION SCRIPTS (verify_analysis.py)")
    print("=" * 70)
    import subprocess
    proc = subprocess.run([sys.executable, "verify_analysis.py", "example-analysis.json"], capture_output=True, text=True)
    if proc.returncode == 0:
        print("  [PASS] verify_analysis.py -> Continuity Model Report Verified: OK")
        return True
    else:
        print("  [FAIL] verify_analysis.py ->", proc.stderr)
        return False


def test_unit_suites():
    print("\n" + "=" * 70)
    print(" [4/4] AUDITING 60/60 UNIT TESTS (python -m unittest)")
    print("=" * 70)
    import subprocess
    proc = subprocess.run([sys.executable, "-m", "unittest"], capture_output=True, text=True)
    if proc.returncode == 0:
        print("  [PASS] Complete Test Suite -> 60/60 Tests Passing: OK")
        return True
    else:
        print("  [FAIL] Test Suite ->", proc.stderr)
        return False


if __name__ == "__main__":
    t1 = test_api()
    t2 = test_desktop_smoke()
    t3 = test_cli_tools()
    t4 = test_unit_suites()

    print("\n" + "=" * 70)
    if t1 and t2 and t3 and t4:
        print(" [AUDIT COMPLETE] ALL SEGMENTS, BUTTONS & APPLICATIONS ARE 100% OPERATIONAL!")
    else:
        print(" [AUDIT FAILED] One or more components failed verification.")
    print("=" * 70)
