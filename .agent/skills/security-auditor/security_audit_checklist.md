# Weekly Security Audit Checklist & Scorecard

Inspection rubric and evaluation protocol for weekly security reviews on **IPO Bulletin (`ipobulletin.com`)**.

---

## 1. REST Endpoint Exposure Checks (Pass / Fail)

- [ ] **User Enumeration**: `GET /wp-json/wp/v2/users` returns 401 or hides administrative handles.
- [ ] **Subscriber Confidentiality**: `GET /wp-json/ipob/v1/subscribers` returns 401/403 when called without application credentials.
- [ ] **Merge/Retire Endpoints**: `POST /wp-json/ipob/v1/post-merges` rejects unauthenticated requests.
- [ ] **Application Passwords**: `GET /wp-json/wp/v2/users/me/application-passwords` requires active session auth.

---

## 2. Server & Transport Security

- [ ] **HTTPS Enforced**: All HTTP requests redirect to HTTPS (`301 Moved Permanently`).
- [ ] **HSTS Active**: `Strict-Transport-Security` header present with `includeSubDomains`.
- [ ] **X-Content-Type-Options**: `nosniff` present.
- [ ] **X-Frame-Options**: `SAMEORIGIN` or `DENY` present.
- [ ] **XML-RPC Locked**: `POST /xmlrpc.php` returns 403 Forbidden or is rejected by server firewall.

---

## 3. Git Codebase & Secret Hygiene

- [ ] **No Raw API Keys**: Search codebase for `AIzaSy`, `ghp_`, `github_pat_`, and private keys.
- [ ] **Clean History**: No committed `.env` files or active token strings in the last 50 commits.
- [ ] **Data Directory Rules**: `data/*.db` and bot-written `data/*.json` excluded from commits.
- [ ] **Workflow Logging**: GitHub Actions workflows do not echo or print secret environment variables.

---

## 4. Plugin & Account Governance

- [ ] **Plugin Versions**: All installed plugins verified against current release hashes.
- [ ] **Zero Vulnerable Dependencies**: No unpatched CVEs in Python `requirements.txt`.
- [ ] **Admin Roster**: Confirmed only authorized project owners maintain WordPress administrator privileges.
