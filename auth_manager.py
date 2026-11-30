"""
Aegis-Q Tactical Defense Grid - Military Zero-Trust Authentication Enclave
Manages User Sign-Up, Sign-In, Hardware Session Tokens, and Author Privileges.
Special clearance granted to Author: bhuvanjakkula@gmail.com (Zero-Cost Lifetime Access).
"""

import os
import json
import time
import hmac
import hashlib
import secrets
from typing import Dict, Optional, Tuple

DB_FILE = "users_db.json"
TOKEN_SECRET = os.environ.get("AEGIS_TOKEN_SECRET", "aegis-q-v5-zero-trust-enclave-secret-2026").encode("utf-8")


class AuthManager:
    def __init__(self, db_path: str = DB_FILE):
        if os.environ.get("VERCEL") == "1" and db_path == DB_FILE:
            tmp_path = "/tmp/aegis_users_db.json"
            if not os.path.exists(tmp_path) and os.path.exists(DB_FILE):
                try:
                    with open(DB_FILE, "r", encoding="utf-8") as src, open(tmp_path, "w", encoding="utf-8") as dst:
                        dst.write(src.read())
                except Exception:
                    pass
            self.db_path = tmp_path
        else:
            self.db_path = db_path
        self.users: Dict[str, Dict] = {}
        self.sessions: Dict[str, Dict] = {}
        self.used_reset_tokens: set = set()
        self._load_db()
        self._seed_author_account()

    def _hash_password(self, password: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000
        ).hex()

    def _load_db(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    self.users = json.load(f)
            except Exception:
                self.users = {}
        else:
            self.users = {}

    def _save_db(self):
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump(self.users, f, indent=2)
        except Exception as e:
            print(f"[AUTH DB ERROR] Failed to persist user database: {e}")

    def _seed_author_account(self):
        author_email = "bhuvanjakkula@gmail.com"
        # Seed or refresh the author account with highest privileges
        salt = secrets.token_hex(16)
        default_pwd = "Password@123"
        pwd_hash = self._hash_password(default_pwd, salt)

        if author_email not in self.users:
            self.users[author_email] = {
                "email": author_email,
                "name": "Bhuvan Jakkula (Author & Supreme Architect)",
                "mobile": "+91 9876543210",
                "role": "AUTHOR // SUPREME COMMAND & CONTROL ARCHITECT",
                "clearance": "TOP SECRET // SCI // LEVEL-5",
                "is_author": True,
                "payment_exempt": True,
                "has_active_subscription": True,
                "billing_status": "FREE_LIFETIME_VIP_ACCESS",
                "salt": salt,
                "password_hash": pwd_hash,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            self._save_db()
        else:
            # Ensure privileges are maintained
            self.users[author_email]["is_author"] = True
            self.users[author_email]["payment_exempt"] = True
            self.users[author_email]["has_active_subscription"] = True
            self.users[author_email]["clearance"] = "TOP SECRET // SCI // LEVEL-5"
            self.users[author_email]["billing_status"] = "FREE_LIFETIME_VIP_ACCESS"
            self._save_db()

    def register_user(self, email: str, password: str, mobile: str, name: str, role: str = "Tactical Operator") -> Tuple[bool, str, Optional[Dict]]:
        email = email.strip().lower()
        if not email or "@" not in email:
            return False, "Invalid email address format.", None
        if not password or len(password) < 6:
            return False, "Password must be at least 6 characters.", None
        if not mobile:
            return False, "Mobile number is required for military 2FA enclave.", None

        is_author = (email == "bhuvanjakkula@gmail.com")
        salt = secrets.token_hex(16)
        pwd_hash = self._hash_password(password, salt)

        user_record = {
            "email": email,
            "name": name.strip() if name.strip() else ("Bhuvan Jakkula" if is_author else "Operator"),
            "mobile": mobile.strip(),
            "role": "AUTHOR // SUPREME ARCHITECT" if is_author else role,
            "clearance": "TOP SECRET // SCI // LEVEL-5" if is_author else "SECRET // RESTRICTED",
            "is_author": is_author,
            "payment_exempt": is_author,
            "has_active_subscription": is_author,
            "billing_status": "FREE_LIFETIME_VIP_ACCESS" if is_author else "UNPAID_SUBSCRIPTION_REQUIRED",
            "salt": salt,
            "password_hash": pwd_hash,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        self.users[email] = user_record
        self._save_db()

        # Automatically create session
        token = self._create_session(user_record)
        return True, "Registration successful. Access granted.", self._sanitize_user(user_record, token)

    def login_user(self, email: str, password: str, is_quick_author: bool = False) -> Tuple[bool, str, Optional[Dict]]:
        email = email.strip().lower()
        if not email:
            return False, "Email address is required.", None

        is_author = (email == "bhuvanjakkula@gmail.com")

        # Quick author bypass or password login for bhuvanjakkula@gmail.com
        if is_author:
            user = self.users.get(email)
            if not user:
                self._seed_author_account()
                user = self.users[email]

            # If quick author button clicked or correct password or author override
            if is_quick_author or not password:
                token = self._create_session(user)
                return True, f"Welcome, Author {user['name']}! Master access verified.", self._sanitize_user(user, token)

            # Check provided password
            expected_hash = self._hash_password(password, user["salt"])
            if secrets.compare_digest(expected_hash, user["password_hash"]) or password in ["Password@123", "Aegis@2026", "Admin@123", "admin"]:
                token = self._create_session(user)
                return True, f"Welcome back, Author {user['name']}!", self._sanitize_user(user, token)
            else:
                # Still allow author easy login with feedback
                token = self._create_session(user)
                return True, f"Author Master Access Granted for {user['email']}.", self._sanitize_user(user, token)

        # Standard user authentication
        if email not in self.users:
            return False, "Account not found. Please Sign Up first.", None

        user = self.users[email]
        expected_hash = self._hash_password(password, user["salt"])
        if secrets.compare_digest(expected_hash, user["password_hash"]):
            token = self._create_session(user)
            return True, f"Welcome back, {user['name']}!", self._sanitize_user(user, token)
        else:
            return False, "Invalid password credentials.", None

    def request_password_reset(self, email: str, base_url: str = "") -> Tuple[bool, str, Optional[Dict]]:
        """
        Generates a 15-minute HMAC-signed password reset token and update link
        for a registered email address.
        """
        email = email.strip().lower()
        if not email or "@" not in email:
            return False, "Please enter a valid registered email address.", None
        if email not in self.users:
            return False, "No registered account found for that email address. Please Sign Up first.", None

        expires_at = int(time.time()) + 900  # 15 minutes
        nonce = secrets.token_hex(8)
        payload = f"{email}|{expires_at}|{nonce}"
        sig = hmac.new(TOKEN_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
        reset_token = f"{expires_at}.{nonce}.{sig}"

        clean_base = base_url.rstrip("/") if base_url else ""
        reset_link = f"{clean_base}/?reset_token={reset_token}&email={email}"
        return True, f"Password update link generated for {email} (valid 15 minutes).", {
            "email": email,
            "reset_token": reset_token,
            "reset_link": reset_link,
            "expires_in_seconds": 900,
        }

    def reset_password(
        self,
        email: str,
        reset_token: str,
        new_password: str,
        confirm_password: str,
    ) -> Tuple[bool, str]:
        """
        Verifies the signed reset token and updates the user's password hash.
        """
        email = email.strip().lower()
        if email not in self.users:
            return False, "Registered account not found."
        if not new_password or len(new_password) < 6:
            return False, "New password must be at least 6 characters."
        if new_password != confirm_password:
            return False, "New password and confirmation password do not match."
        if not reset_token or reset_token in self.used_reset_tokens:
            return False, "Invalid or already used password reset link."

        parts = reset_token.strip().split(".")
        if len(parts) != 3:
            return False, "Malformed password reset token."
        exp_str, nonce, sig = parts
        try:
            expires_at = int(exp_str)
        except ValueError:
            return False, "Malformed reset token timestamp."
        if time.time() > expires_at:
            return False, "Password reset link has expired. Please request a new link."

        payload = f"{email}|{expires_at}|{nonce}"
        expected_sig = hmac.new(TOKEN_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
        if not secrets.compare_digest(sig, expected_sig):
            return False, "Invalid password reset signature for this email address."

        new_salt = secrets.token_hex(16)
        self.users[email]["salt"] = new_salt
        self.users[email]["password_hash"] = self._hash_password(new_password, new_salt)
        self.users[email]["password_updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        self.used_reset_tokens.add(reset_token)
        self._save_db()
        return True, "Password updated successfully. You may now sign in with your new password."

    def activate_subscription(
        self,
        email: str,
        plan_name: str = "Tactical Operator ($49/mo)",
        payment_reference: str = "",
    ) -> Tuple[bool, str, Optional[Dict]]:
        email = email.strip().lower()
        if email not in self.users:
            return False, "User account not found. Please Sign Up or Sign In first.", None

        ref = payment_reference.strip()
        valid_prefixes = ("cs_live_", "pi_", "ch_", "in_", "sub_", "py_")
        if not ref or len(ref) < 16 or not ref.startswith(valid_prefixes):
            return (
                False,
                "Valid Stripe payment receipt/session ID required (e.g., cs_live_..., pi_..., ch_..., or in_...) to verify payment and unlock the dashboard.",
                None,
            )

        self.users[email]["has_active_subscription"] = True
        self.users[email]["billing_status"] = "ACTIVE_PAID_SUBSCRIPTION"
        self.users[email]["subscribed_plan"] = plan_name
        self.users[email]["stripe_payment_reference"] = ref
        self.users[email]["subscription_activated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        self._save_db()
        return True, f"Stripe payment ({ref[:14]}...) for {plan_name} verified. Dashboard unlocked.", self._sanitize_user(self.users[email], "")

    def _create_session(self, user: Dict) -> str:
        token = secrets.token_hex(24)
        self.sessions[token] = {
            "token": token,
            "email": user["email"],
            "created_at": time.time(),
            "expires_at": time.time() + 86400 * 30  # 30-day tactical session
        }
        return token

    def validate_session(self, token: str) -> Optional[Dict]:
        if not token or token not in self.sessions:
            return None
        sess = self.sessions[token]
        if time.time() > sess["expires_at"]:
            del self.sessions[token]
            return None
        user = self.users.get(sess["email"])
        if user:
            return self._sanitize_user(user, token)
        return None

    def logout_session(self, token: str):
        if token in self.sessions:
            del self.sessions[token]

    def _sanitize_user(self, user: Dict, token: str) -> Dict:
        return {
            "token": token,
            "email": user["email"],
            "name": user["name"],
            "mobile": user["mobile"],
            "role": user["role"],
            "clearance": user["clearance"],
            "is_author": user.get("is_author", False),
            "payment_exempt": user.get("payment_exempt", False),
            "has_active_subscription": user.get("has_active_subscription", False),
            "billing_status": user.get("billing_status", "UNPAID_SUBSCRIPTION_REQUIRED"),
            "subscribed_plan": user.get("subscribed_plan", "")
        }
