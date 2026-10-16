---
name: security-auditor
description: Performs weekly read-only audits of WordPress REST endpoints, HTTP security headers, XML-RPC lockdown, git repository secret exposure, and plugin versions.
---

# Security Auditor (`security-auditor`)

Use this skill to perform scheduled, non-destructive, read-only security posture evaluations across **IPO Bulletin (`ipobulletin.com`)**, the WordPress hosting environment, public REST API endpoints, and the git codebase.

## Companion Files
- [security_audit_checklist.md](security_audit_checklist.md) — Comprehensive weekly security scorecard, endpoint verification URLs, and vulnerability grading rubric.

---

## 1. Four Core Security Inspection Domains

```
[1. REST API Endpoints] ──> [2. HTTP Headers & XML-RPC]
                                    │
[4. Plugins & Admins] <──── [3. Git Secret Scanner]
```

### Domain 1: Sensitive REST API Endpoint Lockdown
Automated probes check public accessibility of administrative and sensitive endpoints:
1. **User Enumeration**:
   - Probe: `GET https://ipobulletin.com/wp-json/wp/v2/users`
   - Requirement: Must return `401 Unauthorized` or empty/disabled response. Never expose administrator login handles or email addresses.
2. **Subscriber Data Endpoints**:
   - Probe: `GET https://ipobulletin.com/wp-json/ipob/v1/subscribers`
   - Requirement: Must return `401 Unauthorized` or `403 Forbidden` for unauthenticated requests.
3. **Destructive Administrative Endpoints**:
   - Probe: `POST https://ipobulletin.com/wp-json/ipob/v1/post-merges` and `POST /post-retirements`
   - Requirement: Strictly reject calls lacking valid WordPress Application Password authorization.

### Domain 2: HTTP Security Headers & Attack Surface Reduction
1. **XML-RPC Endpoint Lockdown**:
   - Probe: `GET https://ipobulletin.com/xmlrpc.php`
   - Requirement: Must return `403 Forbidden` or `404 Not Found`. XML-RPC pingback attacks and brute-force vectors must be blocked.
2. **Mandatory Security Headers**:
   - `Strict-Transport-Security`: `max-age=31536000; includeSubDomains` (Enforces HTTPS).
   - `X-Content-Type-Options`: `nosniff` (Prevents MIME-sniffing exploits).
   - `X-Frame-Options`: `SAMEORIGIN` or `DENY` (Protects against clickjacking).
   - `Referrer-Policy`: `strict-origin-when-cross-origin`.

### Domain 3: Git History & Repository Secret Scanner
1. **Pattern-Based Credential Detection**:
   Scan commit history, staging areas, and tracked files for high-entropy patterns:
   - GitHub PATs: `ghp_[A-Za-z0-9]{36}`, `github_pat_[A-Za-z0-9_]{82}`
   - Google AI / Gemini Keys: `AIzaSy[A-Za-z0-9_-]{33}`
   - Private Keys: `-----BEGIN (RSA|EC|OPENSSH) PRIVATE KEY-----`
   - WordPress Application Passwords: `[a-z0-9]{4}\s[a-z0-9]{4}\s[a-z0-9]{4}\s[a-z0-9]{4}`
2. **Exclusion Verification**:
   - Verify that `.env`, `.git/config`, `data/*.db`, and bot credentials remain listed in `.gitignore`.

### Domain 4: WordPress Plugins & Administrative Accounts
1. **Plugin Currency Check**:
   - Verify active plugins against their latest published releases.
   - Prohibit unmaintained or abandoned plugins with known unpatched CVEs.
2. **Admin Account Governance**:
   - Confirm administrator accounts match verified project owners.
   - Any unknown user account possessing `administrator` or `editor` roles triggers an immediate critical alert.

---

## 2. Read-Only Execution & Reporting Policy

1. **Strictly Non-Destructive**: The security auditor never modifies server configurations, drops tables, or revokes active accounts. Probing is strictly read-only (`GET` or benign unauthenticated `POST`).
2. **Output Format**: Findings are compiled into a markdown report:
   `h-a-exchange/antigravity-notes/SECURITY_AUDIT_<YYYY-MM-DD>.md`
3. **Owner Remediation**: Any finding requiring hosting-level or database-level intervention is presented as a step-by-step click guide for Raj.
