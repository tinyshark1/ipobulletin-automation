# WordPress Plugin Release Audit (`wp-plugin-release` Skill S7)
**Date:** 2026-10-11 IST  
**Skill Applied:** `.agent/skills/wp-plugin-release/SKILL.md`  
**Scope:** Structural and version audit of all WordPress plugin `.zip` packages in `wp-plugin/dist/` (`ipob-hubs`, `ipob-publisher`, `ipob-mail`) plus `ipob-hubs 1.3.1` built in PR #72.

---

## 1. Archive & Version Parity Matrix

| Zip Archive | Entries | Single Top-Level Dir | Forward Slashes Only | Header Version | Constant Version | Status |
|---|---|---|---|---|---|---|
| `ipob-hubs-1.3.1.zip` *(PR #72)* | 29 | `ipob-hubs/` | Yes | `1.3.1` | `IPOB_HUBS_VERSION = '1.3.1'` | **PASS (Ready for Owner Upload)** |
| `ipob-hubs-1.3.0.zip` *(Rollback)* | 29 | `ipob-hubs/` | Yes | `1.3.0` | `IPOB_HUBS_VERSION = '1.3.0'` | **PASS (Live / Rollback Ready)** |
| `ipob-publisher-1.4.0.zip` *(Live)* | 7 | `ipob-publisher/` | Yes | `1.4.0` | `IPOB_PUBLISHER_VERSION = '1.4.0'` | **PASS (Live on Site)** |
| `ipob-publisher-1.3.1.zip` *(Rollback)* | 3 | `ipob-publisher/` | Yes | `1.3.1` | `IPOB_PUBLISHER_VERSION = '1.3.1'` | **PASS (Rollback Ready)** |
| `ipob-mail-1.9.0.zip` *(Live)* | 12 | `ipob-mail/` | Yes | `1.9.0` | `IPOB_MAIL_VERSION = '1.9.0'` | **PASS (Live on Site)** |
| `ipob-mail-1.8.0.zip` *(Rollback)* | 11 | `ipob-mail/` | Yes | `1.8.0` | `IPOB_MAIL_VERSION = '1.8.0'` | **PASS (Rollback Ready)** |

---

## 2. Live Plugin Version Check on `https://ipobulletin.com`

- **`ipob-publisher`**: Verified via `GET /wp-json/ipob-publisher/v1/outcome` -> `HTTP 200 OK` (confirms `ipob-publisher 1.4.0` is active on production).
- **`ipob-hubs`**: Currently running `1.3.0` on production; `ipob-hubs-1.3.1.zip` is packaged in PR #72 with:
  - Homepage H1 injection & duplicate `WebSite`/`Organization` JSON-LD filtering
  - Sitemap exclusion of `noindex` and `_ipob_retired` 301 posts across both WP Core and AIOSEO sitemaps
  - Explicit `width`/`height`/`decoding="async"`/`fetchpriority` attributes for Core Web Vitals
  - Rollback zip `wp-plugin/dist/ipob-hubs-1.3.0.zip` preserved alongside `ipob-hubs-1.3.1.zip`.
