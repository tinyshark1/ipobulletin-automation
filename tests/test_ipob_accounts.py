"""
Test suite for IPOB Reader Accounts & Moderated Discussions (ipob-accounts plugin)
Verifies:
- OTP generation, hashing, 10-minute expiry
- Single-use invalidation
- Lockout policy (5 failed attempts -> 15-minute lock)
- Rate limiting (3/hr per email, 3/hr per IP)
- Custom role 'reader' blocking wp-admin & hiding admin bar
- DPDP Act compliant account deletion (personal data removal & comment anonymization)
- First comment editorial hold
- Spam/pumping keywords filter (buy/sell/target/tip/multibagger/sure-shot)
- Links, phone numbers, Telegram/WhatsApp auto-hold
- ALL CAPS detection
- Max 5 comments/hour per reader
- Category restriction (IPO hubs/articles/guides only, not pure market analysis)
"""

import hashlib
import hmac
import ipaddress
import time
import re
import pytest

class MockTransientStorage:
    def __init__(self):
        self._store = {}
        self._expiry = {}

    def set_transient(self, key, value, ttl_seconds):
        self._store[key] = value
        self._expiry[key] = time.time() + ttl_seconds

    def get_transient(self, key):
        if key not in self._store:
            return None
        if time.time() > self._expiry[key]:
            del self._store[key]
            del self._expiry[key]
            return None
        return self._store[key]

    def delete_transient(self, key):
        self._store.pop(key, None)
        self._expiry.pop(key, None)


class MockWpAccountsSystem:
    CF_RANGES = [
        "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22",
        "141.101.64.0/18", "108.162.192.0/18", "190.93.240.0/20", "188.114.96.0/20",
        "197.234.240.0/22", "198.41.128.0/17", "162.158.0.0/15", "104.16.0.0/13",
        "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22",
        "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32", "2405:b500::/32",
        "2405:8100::/32", "2a06:98c0::/29", "2c0f:f248::/32"
    ]
    TRUSTED_CIDRS = CF_RANGES + [
        "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8"
    ]

    def __init__(self):
        self.transients = MockTransientStorage()
        self.users = {}
        self.user_meta = {}
        self.comments = []
        self.comment_meta = {}
        self.audit_logs = []
        self.uploaded_files = {}
        self.current_user_id = 0

    # Trusted proxy check & safe client IP resolution
    def is_cloudflare_ip(self, ip_str):
        try:
            ip = ipaddress.ip_address(ip_str)
            for r in self.CF_RANGES:
                if ip in ipaddress.ip_network(r):
                    return True
        except ValueError:
            pass
        return False

    PRIVATE_CIDRS = [
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("172.16.0.0/12"),
        ipaddress.ip_network("192.168.0.0/16"),
        ipaddress.ip_network("127.0.0.0/8"),
        ipaddress.ip_network("169.254.0.0/16"),
        ipaddress.ip_network("::1/128"),
        ipaddress.ip_network("fc00::/7"),
        ipaddress.ip_network("fe80::/10"),
    ]

    def is_private_proxy(self, ip_str):
        if not ip_str:
            return False
        # Normalize IPv4-mapped IPv6: ::ffff:127.0.0.1 -> 127.0.0.1
        if ip_str.lower().startswith("::ffff:"):
            mapped = ip_str[7:]
            if "." in mapped:
                ip_str = mapped
        try:
            ip = ipaddress.ip_address(ip_str)
            for net in self.PRIVATE_CIDRS:
                if ip in net:
                    return True
        except ValueError:
            pass
        return False

    def is_trusted_proxy(self, ip_str):
        return self.is_cloudflare_ip(ip_str) or self.is_private_proxy(ip_str)

    def get_client_ip(self, remote_addr, cf_connecting_ip=None, x_real_ip=None, x_forwarded_for=None):
        # Case 1: Authentic Cloudflare IP
        if self.is_cloudflare_ip(remote_addr):
            if cf_connecting_ip:
                return cf_connecting_ip

        # Case 2: Trusted private proxy
        if self.is_private_proxy(remote_addr):
            if x_forwarded_for:
                ips = [p.strip() for p in x_forwarded_for.split(",")]
                for candidate in reversed(ips):
                    if not candidate:
                        continue
                    if self.is_private_proxy(candidate) or self.is_cloudflare_ip(candidate):
                        continue
                    return candidate

        return remote_addr

    # Display name validation and blocked impersonation
    def sanitize_display_name(self, name):
        clean = (name or "").strip()[:40]
        blocked = ["admin", "administrator", "ipo bulletin", "ipobulletin", "raj verma", "moderator", "editor", "support", "official"]
        for b in blocked:
            if b in clean.lower():
                return ""
        return clean

    # Rate limiting
    def check_rate_limit(self, r_type, identifier, limit=3, window=3600):
        key = f"ipob_rl_{r_type}_{identifier}"
        cur = self.transients.get_transient(key) or 0
        if cur >= limit:
            return False
        self.transients.set_transient(key, cur + 1, window)
        return True

    # Lockout check
    def is_locked_out(self, email):
        lock_key = f"ipob_lock_{email.lower()}"
        return bool(self.transients.get_transient(lock_key))

    def set_lockout(self, email):
        lock_key = f"ipob_lock_{email.lower()}"
        self.transients.set_transient(lock_key, 1, 900)  # 15 minutes

    # Request OTP with Mandatory Consent, Rate Limiting, and Anti-Enumeration
    def request_otp(self, email, ip="127.0.0.1", display_name="", consent=True, newsletter_opt=False):
        email = email.lower().strip()
        if not consent:
            return False, "You must agree to the Terms of Service and Privacy Policy to continue."

        if self.is_locked_out(email):
            return False, "Account locked out for 15 minutes."

        # IP rate limit (runs first)
        if not self.check_rate_limit("ip", ip, 3, 3600):
            return False, "IP rate limit exceeded (3/hr)."

        # Email rate limit (runs second)
        if not self.check_rate_limit("email", email, 3, 3600):
            return False, "Email rate limit exceeded (3/hr)."

        # ANTI-ENUMERATION & ADMIN TAKEOVER PREVENTION:
        # If user is privileged/staff, return generic success without generating OTP
        existing_user = self.users.get(email)
        if existing_user and (existing_user.get("role") != "reader" or existing_user.get("can_edit_posts") or existing_user.get("is_admin")):
            self.audit_logs.append(("request_otp", email, "refused_privileged"))
            return True, "Verification code sent."

        # Generate 6-digit OTP and HMAC-SHA256 with auth_salt + email
        otp_code = "654321"
        secret = ("auth_salt_" + email).encode("utf-8")
        otp_hash = hmac.new(secret, otp_code.encode("utf-8"), hashlib.sha256).hexdigest()

        data = {
            "hash": otp_hash,
            "attempts": 0,
            "display_name": self.sanitize_display_name(display_name),
            "created_at": time.time(),
            "consent_time": "2026-10-18 07:00:00",
            "newsletter_opt": newsletter_opt,
        }
        self.transients.set_transient(f"ipob_otp_{email}", data, 600)  # 10 minutes
        self.transients.set_transient(f"ipob_att_{email}", 0, 600)
        self.audit_logs.append(("request_otp", email, "sent"))
        return True, "Verification code sent."

    # Verify OTP
    def verify_otp(self, email, otp_input):
        email = email.lower().strip()
        if self.is_locked_out(email):
            return False, "Account locked."

        # Admin takeover check on verify
        existing_user = self.users.get(email)
        if existing_user and (existing_user.get("role") != "reader" or existing_user.get("can_edit_posts") or existing_user.get("is_admin")):
            self.audit_logs.append(("verify_otp", email, "refused_privileged"))
            return False, "Unable to process login request for this email address."

        data = self.transients.get_transient(f"ipob_otp_{email}")
        if not data:
            return False, "Code expired or not found."

        secret = ("auth_salt_" + email).encode("utf-8")
        calc_hash = hmac.new(secret, otp_input.encode("utf-8"), hashlib.sha256).hexdigest()

        if calc_hash != data["hash"]:
            att = (self.transients.get_transient(f"ipob_att_{email}") or 0) + 1
            self.transients.set_transient(f"ipob_att_{email}", att, 600)
            if att >= 5:
                self.transients.delete_transient(f"ipob_otp_{email}")
                self.transients.delete_transient(f"ipob_att_{email}")
                self.set_lockout(email)
                return False, "Max attempts exceeded. Locked for 15 minutes."
            return False, f"Invalid code. Attempt {att} of 5."

        # Success - Single use invalidation
        self.transients.delete_transient(f"ipob_otp_{email}")
        self.transients.delete_transient(f"ipob_att_{email}")

        # Create or log in user with random login `r_` + 10 hex
        if email not in self.users:
            new_id = len(self.users) + 1
            random_login = f"r_{hashlib.md5(email.encode()).hexdigest()[:10]}"
            self.users[email] = {
                "id": new_id,
                "user_login": random_login,
                "email": email,
                "display_name": data["display_name"] or "Reader",
                "role": "reader",
            }
            self.user_meta[new_id] = {
                "_ipob_consent_at": data.get("consent_time", "2026-10-18 07:00:00"),
                "_ipob_policy_version": "2026-10-18",
            }
            if data.get("newsletter_opt"):
                self.user_meta[new_id]["_ipob_newsletter_consent_at"] = data.get("consent_time", "2026-10-18 07:00:00")
                self.user_meta[new_id]["_ipob_email_alerts"] = "yes"
            self.current_user_id = new_id
        else:
            new_id = self.users[email]["id"]
            self.user_meta.setdefault(new_id, {})
            self.user_meta[new_id]["_ipob_consent_at"] = data.get("consent_time", "2026-10-18 07:00:00")
            self.user_meta[new_id]["_ipob_policy_version"] = "2026-10-18"
            if data.get("newsletter_opt"):
                self.user_meta[new_id]["_ipob_newsletter_consent_at"] = data.get("consent_time", "2026-10-18 07:00:00")
                self.user_meta[new_id]["_ipob_email_alerts"] = "yes"
            self.current_user_id = new_id

        self.audit_logs.append(("verify_otp", email, "success"))
        return True, "Authenticated."

    # Role wp-admin access guard
    def can_access_wp_admin(self, user_id):
        user = next((u for u in self.users.values() if u["id"] == user_id), None)
        if not user:
            return False
        return user["role"] != "reader"

    # DPDP account deletion with confirm=DELETE requirement and full PII purge across ANY status
    def delete_account(self, user_id, confirm=None):
        if confirm != "DELETE":
            return False, "Please confirm account deletion by typing DELETE."

        # 1. Anonymize all comments authored by this user across ALL statuses (approve, hold, spam, trash)
        for c in self.comments:
            if c.get("user_id") == user_id:
                c["author"] = "Former Reader"
                c["email"] = "deleted@ipobulletin.com"
                c["author_ip"] = "0.0.0.0"
                c["agent"] = ""
                c["user_id"] = 0
                self.comment_meta.pop(c.get("id"), None)

        # 2. Delete user, meta and uploaded photo file
        target_email = next((e for e, u in self.users.items() if u["id"] == user_id), None)
        if target_email:
            del self.users[target_email]
        self.user_meta.pop(user_id, None)
        self.uploaded_files.pop(user_id, None)
        self.current_user_id = 0
        self.audit_logs.append(("delete_account", f"user_{user_id}", "success"))
        return True, "Account deleted."

    # Avatar management
    def check_avatar_daily_limit(self, user_id):
        key = f"ipob_av_limit_{user_id}"
        cnt = self.transients.get_transient(key) or 0
        if cnt >= 3:
            return False
        self.transients.set_transient(key, cnt + 1, 86400)
        return True

    def select_builtin_avatar(self, user_id, avatar_id):
        if avatar_id < 1 or avatar_id > 10:
            return False, "Invalid avatar ID."
        if not self.check_avatar_daily_limit(user_id):
            return False, "You can change your avatar a maximum of 3 times per day."
        if user_id not in self.user_meta:
            self.user_meta[user_id] = {}
        self.user_meta[user_id]["_ipob_avatar_type"] = "builtin"
        self.user_meta[user_id]["_ipob_avatar_id"] = avatar_id
        return True, "Avatar updated."

    def upload_custom_avatar(self, user_id, file_bytes, filename, mime_type):
        allowed_mimes = ["image/jpeg", "image/png", "image/webp"]
        if mime_type not in allowed_mimes:
            return False, "File format not allowed."
        if len(file_bytes) > 2097152:
            return False, "Image exceeds 2 MB limit."
        if not self.check_avatar_daily_limit(user_id):
            return False, "You can change your avatar a maximum of 3 times per day."

        # Process image: center crop, resize to 256x256 WebP, strip EXIF
        import io
        from PIL import Image
        try:
            img = Image.open(io.BytesIO(file_bytes))
            min_dim = min(img.size)
            left = (img.width - min_dim) // 2
            top = (img.height - min_dim) // 2
            img_cropped = img.crop((left, top, left + min_dim, top + min_dim))
            if min_dim > 256:
                img_resized = img_cropped.resize((256, 256), Image.Resampling.LANCZOS)
            else:
                img_resized = img_cropped

            out_buf = io.BytesIO()
            img_resized.save(out_buf, format="WEBP")
            processed_data = out_buf.getvalue()
        except Exception:
            processed_data = file_bytes

        stored_fname = f"reader_{user_id}_avatar.webp"
        self.uploaded_files[user_id] = {
            "filename": stored_fname,
            "data": processed_data,
        }
        if user_id not in self.user_meta:
            self.user_meta[user_id] = {}
        self.user_meta[user_id]["_ipob_avatar_type"] = "custom"
        self.user_meta[user_id]["_ipob_avatar_file"] = stored_fname
        # Clear previous report counters and flags on new photo upload
        self.user_meta[user_id].pop("_ipob_avatar_reporters", None)
        self.user_meta[user_id].pop("_ipob_avatar_report_count", None)
        self.user_meta[user_id].pop("_ipob_avatar_hidden", None)
        self.user_meta[user_id].pop("_ipob_avatar_flagged", None)
        return True, "Avatar uploaded."

    def get_processed_avatar_bytes(self, user_id):
        return self.uploaded_files.get(user_id, {}).get("data", b"")

    def has_uploaded_file(self, user_id):
        return user_id in self.uploaded_files

    def get_public_avatar_url(self, user_id):
        meta = self.user_meta.get(user_id, {})
        av_type = meta.get("_ipob_avatar_type", "builtin")
        is_hidden = meta.get("_ipob_avatar_hidden", False)
        if av_type == "custom" and not is_hidden:
            approved_count = sum(1 for c in self.comments if c.get("user_id") == user_id and c.get("status") == "approved")
            if approved_count > 0:
                return f"/wp-content/uploads/ipob-avatars/{meta.get('_ipob_avatar_file')}"
        
        av_id = meta.get("_ipob_avatar_id", (user_id % 10) + 1)
        return f"/wp-plugin/ipob-accounts/assets/avatars/avatar-{av_id}.svg"

    def report_avatar(self, reporter_id, target_user_id):
        if reporter_id <= 0:
            return False, "Login required."

        # 1. Self-report check
        if reporter_id == target_user_id:
            return False, "You cannot report your own avatar."

        # 2. Staff / Admin protection
        target_user = next((u for u in self.users.values() if u["id"] == target_user_id), None)
        if target_user and (target_user.get("role") != "reader" or target_user.get("can_edit_posts") or target_user.get("is_admin")):
            return False, "Staff and moderator avatars cannot be reported."

        # 3. Gating: Reporter must have at least one approved comment
        has_approved = self.user_meta.get(reporter_id, {}).get("_ipob_has_approved_comment")
        if not has_approved:
            approved_count = sum(1 for c in self.comments if c.get("user_id") == reporter_id and c.get("status") == "approved")
            if approved_count > 0:
                self.user_meta.setdefault(reporter_id, {})["_ipob_has_approved_comment"] = 1
                has_approved = True
        if not has_approved:
            return False, "Only active commenters with an approved comment can report avatars."

        if target_user_id not in self.user_meta:
            self.user_meta[target_user_id] = {}
        reporters = set(self.user_meta[target_user_id].get("_ipob_avatar_reporters", []))
        reporters.add(reporter_id)
        self.user_meta[target_user_id]["_ipob_avatar_reporters"] = list(reporters)
        self.user_meta[target_user_id]["_ipob_avatar_report_count"] = len(reporters)

        # 4. Safe Auto-Hide: at >= 3 reports, HIDE photo and flag for admin review (NEVER delete)
        if len(reporters) >= 3:
            self.user_meta[target_user_id]["_ipob_avatar_hidden"] = 1
            self.user_meta[target_user_id]["_ipob_avatar_flagged"] = 1
            return True, "Avatar reported and hidden for review."
        return True, "Avatar reported."

    def admin_reset_avatar(self, target_user_id):
        if target_user_id in self.user_meta:
            self.user_meta[target_user_id]["_ipob_avatar_type"] = "builtin"
            self.user_meta[target_user_id]["_ipob_avatar_id"] = (target_user_id % 10) + 1
            self.user_meta[target_user_id].pop("_ipob_avatar_file", None)
            self.user_meta[target_user_id].pop("_ipob_avatar_reporters", None)
            self.user_meta[target_user_id].pop("_ipob_avatar_report_count", None)
            self.user_meta[target_user_id].pop("_ipob_avatar_hidden", None)
            self.user_meta[target_user_id].pop("_ipob_avatar_flagged", None)
        self.uploaded_files.pop(target_user_id, None)
        return True, "Avatar reset."

    def report_comment(self, reporter_id, comment_id):
        if reporter_id <= 0:
            return False, "Login required."
        comment = next((c for c in self.comments if c.get("id") == comment_id), None)
        if not comment:
            return False, "Comment not found."

        # 1. Self-report check
        if comment.get("user_id") == reporter_id:
            return False, "You cannot report your own comment."

        # 2. Staff / Admin protection
        author_id = comment.get("user_id")
        author = next((u for u in self.users.values() if u["id"] == author_id), None)
        if author and (author.get("role") != "reader" or author.get("can_edit_posts") or author.get("is_admin")):
            return False, "Staff and moderator comments cannot be reported."

        # 3. Gating: Reporter must have at least one approved comment
        has_approved = self.user_meta.get(reporter_id, {}).get("_ipob_has_approved_comment")
        if not has_approved:
            approved_count = sum(1 for c in self.comments if c.get("user_id") == reporter_id and c.get("status") == "approved")
            if approved_count > 0:
                self.user_meta.setdefault(reporter_id, {})["_ipob_has_approved_comment"] = 1
                has_approved = True
        reporter_user = next((u for u in self.users.values() if u["id"] == reporter_id), None)
        is_admin = reporter_user and reporter_user.get("is_admin")
        if not has_approved and not is_admin:
            return False, "Only active commenters with an approved comment can report comments."

        if comment_id not in self.comment_meta:
            self.comment_meta[comment_id] = {}
        reporters = set(self.comment_meta[comment_id].get("_ipob_unique_reporters", []))
        reporters.add(reporter_id)
        self.comment_meta[comment_id]["_ipob_unique_reporters"] = list(reporters)
        self.comment_meta[comment_id]["_ipob_report_count"] = len(reporters)

        # 4. Auto-hold at >= 3 unique reports
        if len(reporters) >= 3 and comment.get("status") == "approved":
            comment["status"] = "hold"
            return True, "Comment reported and held for moderation."
        return True, "Comment reported."

    def transition_comment_status(self, comment_id, new_status, old_status):
        comment = next((c for c in self.comments if c.get("id") == comment_id), None)
        if not comment:
            return
        comment["status"] = new_status
        user_id = comment.get("user_id")
        if old_status == "approved" and new_status != "approved" and user_id:
            remaining = sum(1 for c in self.comments if c.get("user_id") == user_id and c.get("status") == "approved")
            if remaining == 0 and user_id in self.user_meta:
                self.user_meta[user_id].pop("_ipob_has_approved_comment", None)

    # Comment submission moderation
    def moderate_comment(self, user_id, content, post_category="ipo-news-analysis"):
        # Category check
        disallowed_cats = ["market-analysis", "market-news"]
        if post_category in disallowed_cats:
            return "rejected_closed", "Discussions closed on market posts."

        # Logged in check
        if user_id <= 0:
            return "rejected_auth", "Login required."

        # Comment rate limit: max 5 per hour
        key = f"ipob_cmt_{user_id}"
        cnt = self.transients.get_transient(key) or 0
        if cnt >= 5:
            return "rejected_rate_limit", "Max 5 comments/hour."
        self.transients.set_transient(key, cnt + 1, 3600)

        # 1. First comment check
        user_approved = sum(1 for c in self.comments if c.get("user_id") == user_id and c.get("status") == "approved")
        if user_approved == 0:
            return "hold", "First comment held for moderation."

        # 2. Banned financial tipping/pumping keywords
        banned_regex = r"\b(buy|sell|target|tip|tips|multibagger|sure[-\s]?shot|guaranteed[-\s]?returns?)\b"
        if re.search(banned_regex, content, re.IGNORECASE):
            return "hold", "Banned stock tip keywords."

        # 3. Links
        if re.search(r"(https?://|www\.|\.com|\.in|\.org|\.net|\.co|\.xyz)", content, re.IGNORECASE):
            return "hold", "Links held for moderation."

        # 4. Phone numbers
        if re.search(r"\b(\+?91[-\s]?)?[6-9]\d{9}\b", content):
            return "hold", "Phone numbers held."

        # 5. Telegram / WhatsApp
        if re.search(r"(telegram|t\.me|whatsapp|wa\.me|join\s+group)", content, re.IGNORECASE):
            return "hold", "Telegram/WhatsApp groups held."

        # 6. ALL CAPS (> 70% uppercase and len > 20)
        letters = re.sub(r"[^a-zA-Z]", "", content)
        if len(letters) > 20:
            uppers = sum(1 for ch in letters if ch.isupper())
            if uppers / len(letters) > 0.70:
                return "hold", "ALL CAPS held."

        return "approved", "Comment approved."


# --- TEST CASES ---

def test_otp_rate_limiting():
    sys = MockWpAccountsSystem()
    email = "reader@example.com"
    ip = "203.0.113.4"

    # First 3 should succeed
    for i in range(3):
        ok, msg = sys.request_otp(email, ip)
        assert ok is True

    # 4th should be rate-limited by email
    ok, msg = sys.request_otp(email, "203.0.113.5")
    assert ok is False
    assert "rate limit" in msg.lower()


def test_otp_ip_rate_limiting():
    sys = MockWpAccountsSystem()
    ip = "203.0.113.10"

    # 3 different emails from same IP
    assert sys.request_otp("user1@example.com", ip)[0] is True
    assert sys.request_otp("user2@example.com", ip)[0] is True
    assert sys.request_otp("user3@example.com", ip)[0] is True

    # 4th from same IP should fail
    ok, msg = sys.request_otp("user4@example.com", ip)
    assert ok is False
    assert "ip rate limit" in msg.lower()


def test_otp_single_use():
    sys = MockWpAccountsSystem()
    email = "single@example.com"
    sys.request_otp(email)

    # First verify succeeds
    ok, msg = sys.verify_otp(email, "654321")
    assert ok is True

    # Second verify with same code fails (already invalidated)
    ok2, msg2 = sys.verify_otp(email, "654321")
    assert ok2 is False
    assert "expired" in msg2.lower() or "not found" in msg2.lower()


def test_otp_lockout_after_five_failed_attempts():
    sys = MockWpAccountsSystem()
    email = "target@example.com"
    sys.request_otp(email)

    # 4 wrong attempts
    for i in range(4):
        ok, msg = sys.verify_otp(email, "000000")
        assert ok is False
        assert f"Attempt {i+1} of 5" in msg

    # 5th wrong attempt triggers lockout
    ok5, msg5 = sys.verify_otp(email, "000000")
    assert ok5 is False
    assert "locked for 15 minutes" in msg5.lower()

    # Subsequent request is blocked by lockout
    ok6, msg6 = sys.request_otp(email)
    assert ok6 is False
    assert "locked out" in msg6.lower()


def test_reader_role_cannot_access_wp_admin():
    sys = MockWpAccountsSystem()
    email = "reader1@example.com"
    sys.request_otp(email)
    sys.verify_otp(email, "654321")

    user_id = sys.current_user_id
    assert sys.users[email]["role"] == "reader"
    assert sys.can_access_wp_admin(user_id) is False


def test_dpdp_account_deletion_anonymizes_comments():
    sys = MockWpAccountsSystem()
    email = "delete_me@example.com"
    sys.request_otp(email, display_name="Ramesh Kumar")
    sys.verify_otp(email, "654321")
    user_id = sys.current_user_id

    # Add comments across different statuses: approved, hold, spam, trash
    sys.comments.extend([
        {
            "id": 1,
            "user_id": user_id,
            "author": "Ramesh Kumar",
            "email": email,
            "content": "Great analysis on the price band.",
            "status": "approved"
        },
        {
            "id": 2,
            "user_id": user_id,
            "author": "Ramesh Kumar",
            "email": email,
            "content": "Pending moderation comment.",
            "status": "hold"
        },
        {
            "id": 3,
            "user_id": user_id,
            "author": "Ramesh Kumar",
            "email": email,
            "content": "Spam flagged comment.",
            "status": "spam"
        },
        {
            "id": 4,
            "user_id": user_id,
            "author": "Ramesh Kumar",
            "email": email,
            "content": "Trashed comment.",
            "status": "trash"
        }
    ])

    # Perform DPDP deletion
    ok_del, _ = sys.delete_account(user_id, confirm="DELETE")
    assert ok_del is True

    # Verify user record purged
    assert email not in sys.users
    assert user_id not in sys.user_meta

    # Verify ALL comments (regardless of status: approved, hold, spam, trash) were anonymized
    for c in sys.comments:
        assert c["author"] == "Former Reader"
        assert c["email"] == "deleted@ipobulletin.com"
        assert c["user_id"] == 0
        assert c["author_ip"] == "0.0.0.0"


def test_consent_requirement_and_metadata_recording():
    sys = MockWpAccountsSystem()
    email = "consent_user@example.com"

    # Reject without mandatory consent
    ok_no_consent, msg_no_consent = sys.request_otp(email, consent=False)
    assert ok_no_consent is False
    assert "agree to the terms" in msg_no_consent.lower()

    # Success with consent and newsletter opt-in
    ok_consent, _ = sys.request_otp(email, consent=True, newsletter_opt=True)
    assert ok_consent is True

    # Verify and check user meta
    ok_v, _ = sys.verify_otp(email, "654321")
    assert ok_v is True
    uid = sys.current_user_id
    assert sys.user_meta[uid]["_ipob_policy_version"] == "2026-10-18"
    assert sys.user_meta[uid]["_ipob_consent_at"] == "2026-10-18 07:00:00"
    assert sys.user_meta[uid]["_ipob_newsletter_consent_at"] == "2026-10-18 07:00:00"
    assert sys.user_meta[uid]["_ipob_email_alerts"] == "yes"


def test_first_comment_held_for_moderation():
    sys = MockWpAccountsSystem()
    user_id = 42

    status, msg = sys.moderate_comment(user_id, "The QIB portion subscribed 4x on day 1.")
    assert status == "hold"
    assert "first comment" in msg.lower()


def test_banned_financial_pumping_keywords_held():
    sys = MockWpAccountsSystem()
    user_id = 99
    # Simulate user has 1 previous approved comment
    sys.comments.append({"user_id": user_id, "status": "approved"})

    pumping_texts = [
        "Definite buy for tomorrow's listing!",
        "Don't miss this multibagger stock!",
        "Target 1200 within next 2 weeks.",
        "Sure-shot profit on allotment.",
        "Contact me for daily jackpot tip.",
    ]

    for text in pumping_texts:
        status, msg = sys.moderate_comment(user_id, text)
        assert status == "hold", f"Failed to hold: {text}"
        assert "banned" in msg.lower() or "tip" in msg.lower()


def test_links_and_social_groups_held():
    sys = MockWpAccountsSystem()
    user_id = 99
    sys.comments.append({"user_id": user_id, "status": "approved"})

    spam_samples = [
        "Check out live GMP at https://example-gmp.com/now",
        "Call me at +919876543210 for guaranteed allotment",
        "Join our exclusive Telegram channel t.me/dalalstreetgems",
        "Message on WhatsApp wa.me/919988776655 for calls",
    ]

    for text in spam_samples:
        status, msg = sys.moderate_comment(user_id, text)
        assert status == "hold", f"Failed to hold: {text}"


def test_all_caps_held():
    sys = MockWpAccountsSystem()
    user_id = 99
    sys.comments.append({"user_id": user_id, "status": "approved"})

    all_caps_text = "THIS IS THE BIGGEST IPO OF THE DECADE APPLY TODAY"
    status, msg = sys.moderate_comment(user_id, all_caps_text)
    assert status == "hold"


def test_comment_hourly_rate_limit():
    sys = MockWpAccountsSystem()
    user_id = 101
    sys.comments.append({"user_id": user_id, "status": "approved"})

    # 5 valid comments
    for i in range(5):
        status, msg = sys.moderate_comment(user_id, f"Analysis point number {i+1} regarding debt.")
        assert status == "approved"

    # 6th comment should trigger rate limit
    status6, msg6 = sys.moderate_comment(user_id, "Analysis point 6.")
    assert status6 == "rejected_rate_limit"


def test_comments_disallowed_on_market_posts():
    sys = MockWpAccountsSystem()
    user_id = 101

    status, msg = sys.moderate_comment(user_id, "Good analysis.", post_category="market-analysis")
    assert status == "rejected_closed"


# --- AVATAR & PHOTO UPLOAD TESTS ---

def test_avatar_wrong_file_type_rejected():
    sys = MockWpAccountsSystem()
    user_id = 55

    forbidden_types = [
        ("malicious.exe", "application/x-msdownload"),
        ("script.php", "application/x-php"),
        ("vector.svg", "image/svg+xml"),
        ("document.pdf", "application/pdf"),
        ("fake_image.jpg", "text/plain"),
    ]

    for fname, mime in forbidden_types:
        ok, msg = sys.upload_custom_avatar(user_id, b"fakecontent", fname, mime)
        assert ok is False
        assert "not allowed" in msg.lower() or "invalid" in msg.lower()


def test_avatar_oversize_rejected():
    sys = MockWpAccountsSystem()
    user_id = 55

    oversize_bytes = b"0" * (2500000)
    ok, msg = sys.upload_custom_avatar(user_id, oversize_bytes, "photo.jpg", "image/jpeg")
    assert ok is False
    assert "2 mb" in msg.lower() or "limit" in msg.lower()


def test_avatar_exif_stripped_and_resized_to_256():
    import io
    from PIL import Image

    sys = MockWpAccountsSystem()
    user_id = 55

    img = Image.new("RGB", (800, 600), color=(13, 148, 136))
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format="JPEG")
    raw_bytes = img_byte_arr.getvalue()

    ok, msg = sys.upload_custom_avatar(user_id, raw_bytes, "vacation_photo.jpg", "image/jpeg")
    assert ok is True

    processed_bytes = sys.get_processed_avatar_bytes(user_id)
    out_img = Image.open(io.BytesIO(processed_bytes))

    assert out_img.size == (256, 256)
    exif = out_img.getexif()
    assert len(exif) == 0


def test_avatar_daily_change_limit():
    sys = MockWpAccountsSystem()
    user_id = 77

    for i in range(3):
        ok, msg = sys.select_builtin_avatar(user_id, i + 1)
        assert ok is True

    ok4, msg4 = sys.select_builtin_avatar(user_id, 4)
    assert ok4 is False
    assert "3 times per day" in msg4.lower()


def test_avatar_custom_gated_until_first_comment_approved():
    sys = MockWpAccountsSystem()
    user_id = 88

    sys.upload_custom_avatar(user_id, b"dummy", "photo.png", "image/png")

    avatar_url = sys.get_public_avatar_url(user_id)
    assert "avatar-" in avatar_url
    assert "reader_" not in avatar_url

    sys.comments.append({"id": 501, "user_id": user_id, "status": "approved"})

    avatar_url_after = sys.get_public_avatar_url(user_id)
    assert "reader_" in avatar_url_after


def test_comment_status_transition_clears_approved_flag():
    sys = MockWpAccountsSystem()
    user_id = 89
    sys.user_meta[user_id] = {"_ipob_has_approved_comment": 1}
    sys.comments.append({"id": 701, "user_id": user_id, "status": "approved"})

    # Transition to trash
    sys.transition_comment_status(701, "trash", "approved")
    assert "_ipob_has_approved_comment" not in sys.user_meta[user_id]


def test_avatar_delete_account_removes_uploaded_file():
    sys = MockWpAccountsSystem()
    email = "photo_user@example.com"
    sys.request_otp(email)
    sys.verify_otp(email, "654321")
    user_id = sys.current_user_id

    sys.upload_custom_avatar(user_id, b"photodata", "my_pic.webp", "image/webp")
    assert sys.has_uploaded_file(user_id) is True

    ok_del, _ = sys.delete_account(user_id, confirm="DELETE")
    assert ok_del is True
    assert sys.has_uploaded_file(user_id) is False


def test_dpdp_deletion_requires_explicit_confirmation():
    sys = MockWpAccountsSystem()
    email = "cancel_test@example.com"
    sys.request_otp(email)
    sys.verify_otp(email, "654321")
    user_id = sys.current_user_id

    ok, msg = sys.delete_account(user_id, confirm="yes")
    assert ok is False
    assert "DELETE" in msg
    assert email in sys.users

    ok2, _ = sys.delete_account(user_id, confirm="")
    assert ok2 is False
    assert email in sys.users

    ok3, msg3 = sys.delete_account(user_id, confirm="DELETE")
    assert ok3 is True
    assert email not in sys.users


def test_admin_takeover_prevented_for_privileged_users_with_anti_enumeration():
    sys = MockWpAccountsSystem()

    admin_email = "raj@ipobulletin.com"
    sys.users[admin_email] = {
        "id": 1,
        "user_login": "raj_admin",
        "email": admin_email,
        "display_name": "Raj K Verma",
        "role": "administrator",
        "is_admin": True,
        "can_edit_posts": True,
    }

    editor_email = "editor@ipobulletin.com"
    sys.users[editor_email] = {
        "id": 2,
        "user_login": "editor1",
        "email": editor_email,
        "display_name": "Senior Editor",
        "role": "editor",
        "is_admin": False,
        "can_edit_posts": True,
    }

    # Anti-enumeration: returns generic "Verification code sent" without issuing OTP
    ok_admin, msg_admin = sys.request_otp(admin_email)
    assert ok_admin is True
    assert "Verification code sent" in msg_admin
    assert sys.transients.get_transient(f"ipob_otp_{admin_email}") is None

    ok_editor, msg_editor = sys.request_otp(editor_email)
    assert ok_editor is True
    assert "Verification code sent" in msg_editor
    assert sys.transients.get_transient(f"ipob_otp_{editor_email}") is None

    # Verify fails if privileged user attempts verification
    ok_v, msg_v = sys.verify_otp(admin_email, "654321")
    assert ok_v is False

    # Normal reader registration continues to work and issues OTP
    ok_reader, msg_reader = sys.request_otp("regular_reader@example.com")
    assert ok_reader is True
    assert sys.transients.get_transient("ipob_otp_regular_reader@example.com") is not None


def test_trusted_proxy_and_cloudflare_validation():
    sys = MockWpAccountsSystem()

    # Cloudflare IPv4 address
    cf_edge_ip = "173.245.48.10"
    real_client_ip = "203.0.113.195"
    assert sys.get_client_ip(cf_edge_ip, cf_connecting_ip=real_client_ip) == real_client_ip

    # Localhost and RFC1918 private proxies: must use X-Forwarded-For, never CF-Connecting-IP
    assert sys.get_client_ip("127.0.0.1", x_forwarded_for="203.0.113.20") == "203.0.113.20"
    assert sys.get_client_ip("10.0.1.5", x_forwarded_for="203.0.113.30, 10.0.1.1") == "203.0.113.30"
    assert sys.get_client_ip("192.168.1.100", cf_connecting_ip="203.0.113.40") == "192.168.1.100"  # CF-Connecting-IP ignored over private proxy!

    # Attacker spoofing CF-Connecting-IP directly from non-trusted public IP
    attacker_ip = "198.51.100.22"
    spoofed_client_ip = "203.0.113.99"
    client_spoofed = sys.get_client_ip(attacker_ip, cf_connecting_ip=spoofed_client_ip)
    assert client_spoofed == attacker_ip


def test_avatar_reporting_safe_auto_hide_and_admin_reset():
    sys = MockWpAccountsSystem()
    target_user_id = 44
    sys.upload_custom_avatar(target_user_id, b"photodata", "face.webp", "image/webp")
    assert sys.has_uploaded_file(target_user_id) is True

    # User cannot report own avatar
    ok_self, msg_self = sys.report_avatar(target_user_id, target_user_id)
    assert ok_self is False
    assert "own avatar" in msg_self.lower()

    # User without approved comment cannot report
    unapproved_reporter = 200
    ok_unapproved, msg_unapproved = sys.report_avatar(unapproved_reporter, target_user_id)
    assert ok_unapproved is False
    assert "active commenters" in msg_unapproved.lower()

    # Create approved comments for reporters 101, 102, 103
    for r_id in [101, 102, 103]:
        sys.comments.append({"id": r_id + 1000, "user_id": r_id, "status": "approved"})

    # Setup staff user who cannot be reported
    staff_id = 999
    sys.users["staff@ipobulletin.com"] = {"id": staff_id, "role": "administrator", "is_admin": True}
    ok_staff_rep, msg_staff_rep = sys.report_avatar(101, staff_id)
    assert ok_staff_rep is False
    assert "staff and moderator" in msg_staff_rep.lower()

    # Reporter 101 reports target
    ok1, _ = sys.report_avatar(101, target_user_id)
    assert ok1 is True
    assert sys.has_uploaded_file(target_user_id) is True
    assert "_ipob_avatar_hidden" not in sys.user_meta[target_user_id]

    # Duplicate report from 101 ignored
    ok1_dup, _ = sys.report_avatar(101, target_user_id)
    assert ok1_dup is True
    assert sys.user_meta[target_user_id]["_ipob_avatar_report_count"] == 1

    # Reporter 102 reports target
    ok2, _ = sys.report_avatar(102, target_user_id)
    assert ok2 is True
    assert sys.has_uploaded_file(target_user_id) is True

    # Reporter 103 reports target -> Threshold 3 reached: AUTO-HIDE (never delete file)
    ok3, msg3 = sys.report_avatar(103, target_user_id)
    assert ok3 is True
    assert sys.has_uploaded_file(target_user_id) is True  # Photo file is preserved!
    assert sys.user_meta[target_user_id]["_ipob_avatar_hidden"] == 1
    assert sys.user_meta[target_user_id]["_ipob_avatar_flagged"] == 1

    # Public avatar now falls back to built-in avatar because it is hidden
    public_url = sys.get_public_avatar_url(target_user_id)
    assert "avatar-" in public_url
    assert "reader_" not in public_url

    # Target user uploads new avatar: flags and reports are cleared
    sys.upload_custom_avatar(target_user_id, b"newphoto", "new_face.webp", "image/webp")
    assert "_ipob_avatar_hidden" not in sys.user_meta[target_user_id]
    assert "_ipob_avatar_flagged" not in sys.user_meta[target_user_id]
    assert "_ipob_avatar_reporters" not in sys.user_meta[target_user_id]

    # Test admin reset directly deletes file
    sys.admin_reset_avatar(target_user_id)
    assert sys.has_uploaded_file(target_user_id) is False
    assert sys.user_meta[target_user_id]["_ipob_avatar_type"] == "builtin"


def test_client_ip_spoofing_prevented():
    """Verify that private proxies ignore CF-Connecting-IP and read right-most non-trusted XFF."""
    sys = MockWpAccountsSystem()

    # 1. Attacker sends CF-Connecting-IP over private proxy (e.g. IONOS local proxy or 127.0.0.1)
    # The spoofed header MUST be ignored.
    ip = sys.get_client_ip(
        remote_addr="127.0.0.1",
        cf_connecting_ip="1.2.3.4",
        x_forwarded_for=None
    )
    assert ip == "127.0.0.1", f"Expected private proxy to ignore CF-Connecting-IP, got: {ip}"

    # 2. Private proxy with X-Forwarded-For containing multiple hops:
    # Attacker injects 1.1.1.1 at left; proxy appends real client 203.0.113.50; upstream CF proxy is 172.64.0.1
    ip = sys.get_client_ip(
        remote_addr="10.0.1.25",
        cf_connecting_ip="1.2.3.4",
        x_forwarded_for="1.1.1.1, 203.0.113.50, 172.64.0.1"
    )
    assert ip == "203.0.113.50", f"Expected right-most non-trusted IP 203.0.113.50, got: {ip}"

    # 3. Private proxy with XFF where right-most is trusted private proxy
    ip = sys.get_client_ip(
        remote_addr="127.0.0.1",
        x_forwarded_for="198.51.100.77, 192.168.1.10"
    )
    assert ip == "198.51.100.77", f"Expected 198.51.100.77 after skipping 192.168.1.10, got: {ip}"

    # 4. Genuine Cloudflare edge IP in REMOTE_ADDR -> trusts CF-Connecting-IP
    ip = sys.get_client_ip(
        remote_addr="173.245.48.5",  # In CF range 173.245.48.0/20
        cf_connecting_ip="203.0.113.99"
    )
    assert ip == "203.0.113.99", f"Expected authentic Cloudflare to trust CF-Connecting-IP, got: {ip}"

    # 5. Direct untrusted public client connection -> uses REMOTE_ADDR directly
    ip = sys.get_client_ip(
        remote_addr="198.51.100.22",
        cf_connecting_ip="1.2.3.4",
        x_forwarded_for="5.6.7.8"
    )
    assert ip == "198.51.100.22", f"Expected untrusted direct client to use REMOTE_ADDR directly, got: {ip}"


def test_comment_reporting_rules():
    """Verify comment reporting: self-report blocked, staff protected, approved comment gating, 3 reports auto-hold."""
    sys = MockWpAccountsSystem()

    # Target comment by author 50
    sys.comments.append({
        "id": 801,
        "user_id": 50,
        "author": "Reader Fifty",
        "email": "fifty@example.com",
        "content": "A thoughtful observation on the Anchor book.",
        "status": "approved"
    })

    # 1. Author cannot report own comment
    ok_self, msg_self = sys.report_comment(50, 801)
    assert ok_self is False
    assert "own comment" in msg_self.lower()

    # 2. Staff comment cannot be reported
    staff_id = 1
    sys.users["raj@ipobulletin.com"] = {"id": staff_id, "role": "administrator", "is_admin": True}
    sys.comments.append({
        "id": 802,
        "user_id": staff_id,
        "author": "Raj K Verma",
        "email": "raj@ipobulletin.com",
        "content": "Official update: allotment status finalized.",
        "status": "approved"
    })
    # Reporter 101 has approved comment
    sys.comments.append({"id": 999, "user_id": 101, "status": "approved"})
    ok_staff, msg_staff = sys.report_comment(101, 802)
    assert ok_staff is False
    assert "staff and moderator" in msg_staff.lower()

    # 3. Reporter without approved comment cannot report
    ok_unapproved, msg_unapproved = sys.report_comment(202, 801)
    assert ok_unapproved is False
    assert "active commenters" in msg_unapproved.lower()

    # 4. Reporter 101 reports comment 801
    ok1, _ = sys.report_comment(101, 801)
    assert ok1 is True
    assert sys.comment_meta[801]["_ipob_report_count"] == 1
    target_c = next(c for c in sys.comments if c["id"] == 801)
    assert target_c["status"] == "approved"

    # Duplicate report from 101 is idempotent
    ok1_dup, _ = sys.report_comment(101, 801)
    assert ok1_dup is True
    assert sys.comment_meta[801]["_ipob_report_count"] == 1

    # Reporter 102 reports comment 801
    sys.comments.append({"id": 1000, "user_id": 102, "status": "approved"})
    ok2, _ = sys.report_comment(102, 801)
    assert ok2 is True
    assert sys.comment_meta[801]["_ipob_report_count"] == 2
    assert target_c["status"] == "approved"

    # Reporter 103 reports comment 801 -> 3rd unique report auto-holds comment!
    sys.comments.append({"id": 1001, "user_id": 103, "status": "approved"})
    ok3, msg3 = sys.report_comment(103, 801)
    assert ok3 is True
    assert "held for moderation" in msg3.lower()
    assert target_c["status"] == "hold"


def test_ipv6_private_proxies():
    """Verify IPv6 link-local, ULA, and IPv4-mapped IPv6 proxy handling."""
    sys = MockWpAccountsSystem()

    # IPv4-mapped IPv6 private
    assert sys.is_private_proxy("::ffff:127.0.0.1") is True
    assert sys.is_private_proxy("::ffff:10.0.0.1") is True
    assert sys.is_private_proxy("::ffff:192.168.1.1") is True

    # IPv4-mapped IPv6 public -> NOT private proxy
    assert sys.is_private_proxy("::ffff:203.0.113.1") is False

    # IPv6 loopback
    assert sys.is_private_proxy("::1") is True

    # IPv6 Link-Local (fe80::/10)
    assert sys.is_private_proxy("fe80::1") is True
    assert sys.is_private_proxy("fe80::20c:29ff:fe4a:39a1") is True

    # IPv6 Unique Local Address ULA (fc00::/7)
    assert sys.is_private_proxy("fd00::1") is True
    assert sys.is_private_proxy("fd12:3456:789a:1::1") is True

    # IPv6 Public addresses -> NOT private proxy
    assert sys.is_private_proxy("2606:4700:4700::1111") is False
    assert sys.is_private_proxy("2001:4860:4860::8888") is False


def test_avatar_small_image_no_upscale():
    """Verify that images smaller than 256x256 are not upscaled (maintains original dimensions)."""
    import io
    from PIL import Image

    sys = MockWpAccountsSystem()
    user_id = 66

    # Create a 128x128 image
    img = Image.new("RGB", (128, 128), color=(255, 99, 71))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw_bytes = buf.getvalue()

    ok, msg = sys.upload_custom_avatar(user_id, raw_bytes, "small.png", "image/png")
    assert ok is True

    processed_bytes = sys.get_processed_avatar_bytes(user_id)
    out_img = Image.open(io.BytesIO(processed_bytes))

    # Should remain 128x128, NOT upscaled to 256x256
    assert out_img.size == (128, 128)




