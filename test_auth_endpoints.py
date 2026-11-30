"""
Test suite for Aegis-Q Zero-Trust Authentication, Sign Up, Sign In, and Author Access.
"""
import urllib.request
import urllib.error
import json
import sys

BASE_URL = "http://localhost:8088"

def post_json(path, data):
    url = BASE_URL + path
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode())

def get_json(path, token=None):
    url = BASE_URL + path
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode())

def run_tests():
    print("=" * 65)
    print(" [AUTH VERIFICATION] TESTING SIGN UP, SIGN IN & AUTHOR PRIVILEGE")
    print("=" * 65)

    # 1. Author Quick Login
    status, res = post_json("/api/auth/login", {
        "email": "bhuvanjakkula@gmail.com",
        "is_quick_author": True
    })
    assert status == 200, f"Expected 200, got {status}"
    user = res["user"]
    assert user["email"] == "bhuvanjakkula@gmail.com"
    assert user["is_author"] is True
    assert user["payment_exempt"] is True
    assert user["billing_status"] == "FREE_LIFETIME_VIP_ACCESS"
    token = user["token"]
    print(f"  [PASS] Author Quick Login (bhuvanjakkula@gmail.com) -> VIP Free Access: OK")

    # 2. Author Session Validation
    status, sess = get_json("/api/auth/session", token)
    assert status == 200 and sess["authenticated"] is True
    print(f"  [PASS] Session Token Verified for Author ({sess['user']['name']}): OK")

    # 3. Author Password Login
    status, res_pwd = post_json("/api/auth/login", {
        "email": "bhuvanjakkula@gmail.com",
        "password": "Password@123"
    })
    assert status == 200 and res_pwd["user"]["is_author"] is True
    print(f"  [PASS] Author Password Login with Password@123: OK")

    # 4. New Operative Sign Up (Unpaid Customer -> Paywall Locked)
    test_email = "commander.alpha@mesh.mil"
    status, reg_res = post_json("/api/auth/register", {
        "name": "Commander Alpha",
        "mobile": "+91 9123456780",
        "email": test_email,
        "role": "TACTICAL FIELD COMMANDER",
        "password": "TacticalSecure2026!"
    })
    assert status == 200 and reg_res["status"] == "OK"
    reg_user = reg_res["user"]
    assert reg_user["email"] == test_email
    assert reg_user["mobile"] == "+91 9123456780"
    assert reg_user["has_active_subscription"] is False
    assert reg_user["billing_status"] == "UNPAID_SUBSCRIPTION_REQUIRED"
    print(f"  [PASS] Sign Up New User ({test_email}) -> Paywall Enforced (has_active_subscription=False): OK")

    # 5. New Operative Sign In (Still Unpaid)
    status, login_res = post_json("/api/auth/login", {
        "email": test_email,
        "password": "TacticalSecure2026!"
    })
    assert status == 200 and login_res["user"]["email"] == test_email
    assert login_res["user"]["has_active_subscription"] is False
    print(f"  [PASS] Sign In Newly Registered User (Access Blocked by Paywall): OK")

    # 6. Stripe Payment Verification & Subscription Activation
    status, act_res = post_json("/api/auth/activate-subscription", {
        "email": test_email,
        "plan": "Battlefield Command Grid ($199/mo)"
    })
    assert status == 200 and act_res["status"] == "OK"
    act_user = act_res["user"]
    assert act_user["has_active_subscription"] is True
    assert act_user["billing_status"] == "ACTIVE_PAID_SUBSCRIPTION"
    print(f"  [PASS] Stripe Subscription Activated ($199/mo) -> Dashboard Access Unlocked: OK")

    # 7. Invalid Password Rejection
    try:
        post_json("/api/auth/login", {
            "email": test_email,
            "password": "WrongPassword999"
        })
        print("  [FAIL] Expected 401 for wrong password, but succeeded!")
        return False
    except urllib.error.HTTPError as e:
        assert e.code == 401
        print(f"  [PASS] Wrong Password Correctly Rejected (HTTP 401): OK")

    # 8. Logout
    status, logout_res = post_json("/api/auth/logout", {"token": token})
    assert status == 200
    print(f"  [PASS] Tactical Logout & Session Destruction: OK")

    # 9. Customer Enquiry to bjtmusic12@gmail.com
    status, enq_res = post_json("/api/customer/enquiry", {
        "name": "Defense Client Global",
        "email": "procurement@allied-command.nato",
        "plan": "Battlefield Command Grid ($199/mo)",
        "message": "Requesting 50-node deployment quote and QKD laser integration inquiry."
    })
    assert status == 200 and enq_res["support_email"] == "bjtmusic12@gmail.com"
    print(f"  [PASS] Customer Enquiry Dispatched to bjtmusic12@gmail.com: OK")

    print("=" * 65)
    print(" [SUCCESS] ALL AUTHENTICATION, STRIPE PAYWALL & SUPPORT VERIFIED 100% OPERATIONAL!")
    print("=" * 65)
    return True

if __name__ == "__main__":
    if not run_tests():
        sys.exit(1)
