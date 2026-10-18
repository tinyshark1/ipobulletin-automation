# Theme 4.0.0-rc13 & Live Image Fix Verification Report

**Date**: 19 October 2026  
**Author**: Antigravity  
**Reviewer**: Claude & Raj K Verma  
**Branch**: `feat/theme4-style2-and-approvals` (PR #134)  
**Status**: Ready for Claude's Review (Never Merge, No Unapproved Live Changes)

---

## 1. Executive Summary

In accordance with [`ORDERS_2026-10-19_1000.md`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/h-a-exchange/claude-notes/ORDERS_2026-10-19_1000.md):
1. **Section 1: Live Image Fix (100% COMPLETE & LIVE VERIFIED)**:
   - Raj approved in writing: `"approve image fix"`.
   - Executed [`tools/fix_live_mismatched_thumbnails.py --execute --approval "approve image fix"`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/tools/fix_live_mismatched_thumbnails.py) targeting **exactly** the 8 identified posts (`5956, 5954, 5950, 5851, 5826, 5714, 5670, 5669`).
   - Created high-res neutral category image [`category-guides.png`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-theme/ipobulletin-v4/assets/images/category-guides.png) (1200x675) and uploaded it **once** to live WordPress Media Library as **Media ID 5959**.
   - Updated each post's featured media to 5959 without deleting old attachments.
   - Audit trail recorded in [`IMAGE_FIX_LOG_2026-10-19.csv`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/h-a-exchange/antigravity-notes/IMAGE_FIX_LOG_2026-10-19.csv) for full revertibility.
   - Cleared page cache and verified HTTP 200, matching `article-featured-image`, and matching `og:image` / `twitter:image` across all 8 live URLs.

2. **Section 2: Theme v4 rc13 Contact Form (COMPLETE & LOCALLY VERIFIED)**:
   - Ported missing `[ipob_contact_form]` shortcode and `ipob_handle_contact_submit` handler to [`wp-theme/ipobulletin-v4/functions.php`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-theme/ipobulletin-v4/functions.php).
   - Designed to match Theme 4.0 Style 2 (Fintech Navy & Teal palette, high contrast, subtle borders, dark mode support).
   - Implemented security and anti-spam measures:
     - Cryptographic Nonce (`ipob_contact_nonce` verified via `wp_verify_nonce`).
     - Honeypot hidden input (`ipob_contact_website` positioned off-screen; any non-empty submission is rejected).
     - Strict rate limiting: **5 submissions per IP hash per hour** (`REMOTE_ADDR` only), utilizing transient storage (`ipob_cf_{md5(ip)}`).
     - Consent disclosure line: *"We use your details only to reply. See Privacy Policy."* with direct hyperlink to `/privacy-policy/`.
     - Clean typography: eliminated all legacy mojibake (`â€”`), replacing with clean UTF-8 em-dash `—` / `&mdash;`.
   - Mail delivery preserved: sent to `contact@ipobulletin.com` with Cc to `profrajverma@gmail.com, raj@ipobulletin.com`.
   - Bumped theme version to `4.0.0-rc13`.
   - Packaged zip: `wp-plugin/dist/ipobulletin-v4.zip` (172,772 bytes = 168.7 KB, well under 200 KB limit).

---

## 2. Section 1: Live Image Fix Audit & Verification

### Attachment Re-assignment Summary
| Post ID | Post Title | Old Attachment | New Attachment | Live Page Status | Live `og:image` Status |
|---|---|---|---|---|---|
| **5956** | Offer for Sale vs Fresh Issue: Where Your IPO Money Actually Goes | 5899 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |
| **5954** | Shareholder Quota in IPOs: How Parent-Company Investors Get a Separate Pool | 5701 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |
| **5950** | sNII vs bNII: The Two HNI Categories in Indian IPOs Explained | 5757 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |
| **5851** | QIB, NII and Retail Quotas: How an IPO Is Split Between Investor Classes | 5746 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |
| **5826** | Anchor Investors in IPOs: Allocation Rules and Why They Matter | 5632 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |
| **5714** | Fixed-Price vs Book-Built IPOs: Key Differences for Investors | 5577 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |
| **5670** | Book Building in IPOs: How Demand Discovers the Final Issue Price | 5554 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |
| **5669** | Price Band vs Cut-off Price: What Ticking 'Cut-off' Really Means | 5568 | **5959** | ✓ HTTP 200 | ✓ `category-guides.png` |

- **Uploaded Asset**: `https://ipobulletin.com/wp-content/uploads/2026/10/category-guides.png` (Media ID: 5959)
- **Reversion Audit Log**: Stored at [`h-a-exchange/antigravity-notes/IMAGE_FIX_LOG_2026-10-19.csv`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/h-a-exchange/antigravity-notes/IMAGE_FIX_LOG_2026-10-19.csv).

---

## 3. Section 2: Contact Form Implementation (rc13)

### Key Features & Enhancements
1. **Shortcode `[ipob_contact_form]`**:
   - Renders cleanly inside `.ipob-contact-card` with fields:
     - Name (`ipob-contact-name`)
     - Email (`ipob-contact-email`)
     - Message (`ipob-contact-message`)
     - Honeypot (`ipob_contact_website`)
     - Consent paragraph linking to `/privacy-policy/`
     - Action submit button `.btn .btn-primary .ipob-contact-submit-btn`
2. **Rate Limiting**:
   - IP hash: `'ipob_cf_' . md5( $_SERVER['REMOTE_ADDR'] )`
   - Max 5 submissions per hour per IP.
   - On 6th attempt, redirects to `?contact=rate_limit` displaying alert: *"Too many messages sent. Please wait an hour before submitting again."*
3. **Spam & Nonce Security**:
   - Honeypot check: trips if `ipob_contact_website` has content -> redirects to `?contact=0`.
   - Nonce check: `wp_verify_nonce( $_POST['ipob_contact_nonce'], 'ipob_contact_submit' )`.
4. **Email Dispatch**:
   - Recipient: `contact@ipobulletin.com`
   - Subject: `[IPO Bulletin] New contact form message from {name}`
   - Headers: `Reply-To: {name} <{email}>`, `Cc: profrajverma@gmail.com, raj@ipobulletin.com`
5. **Clean Typography**:
   - Fixed legacy mojibake `â€”` across all alerts and descriptions.

---

## 4. Comprehensive v3.9.1 vs v4 Theme Audit

A complete line-by-line comparison was performed using [`tools/compare_v3_v4_theme_features.py`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/tools/compare_v3_v4_theme_features.py):

| Component | v3.9.1 Theme | Theme v4 (rc13) | Status / Notes |
|---|---|---|---|
| **Shortcodes** | `[ipob_contact_form]` | `[ipob_contact_form]` | **100% Parity**. (No other shortcodes ever existed in v3). |
| **Page Templates** | 20 templates | 29 templates | All 20 v3 templates exist in v4 + 9 new v4 templates added. |
| **Contact Form Handler** | `admin_post_ipob_contact_submit` | `admin_post_ipob_contact_submit` | Ported to v4 with rate limiting & honeypot. |
| **Subscriber System** | In theme `functions.php` | Moved to plugins (`ipob-accounts`, `ipob-mail`) | Architectural improvement; cleanly decoupled from theme. |
| **Stats Metabox** | `ipob_add_stats_metabox` | Legacy admin metabox | Omitted in v4 in favor of REST / plugin analytics. |
| **Customizer Ads** | `ipob_ads_txt_customizer` | Static / plugin ads.txt | Not required in v4 frontend templates. |
| **Sidebar Widgets** | `ipob_widgets_init` | Modern semantic templates | v4 uses native clean component templates. |

---

## 5. Duplicate Page Resolution: `/contact-us-2/` (Page 5894) → `/contact-us/` (Page 12)

**Execution Summary (Approved by Raj in writing)**:
- **Rule applied**: Never trash. Non-destructive draft retention.
- **Page ID 5894 (`/contact-us-2/`)**: Updated from `publish` to **`draft`** on live WordPress via authenticated REST API (`POST /wp-json/wp/v2/pages/5894`). The page is preserved in draft status for audit history, and is completely inaccessible to public readers (public REST returns 401; public web visits return 404).
- **301 Redirect Rules Configured**:
  1. Added `'contact-us-2' => 'contact-us'` to `IPOB_HUBS_LEGACY_301_MAP` in [`wp-plugin/ipob-hubs/includes/redirects.php`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-plugin/ipob-hubs/includes/redirects.php).
  2. Added `'contact-us-2'` to `IPOB_HUBS_REDIRECTED_PAGE_SLUGS` in [`wp-plugin/ipob-hubs/includes/seo.php`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-plugin/ipob-hubs/includes/seo.php) (excluding it from XML sitemaps).
  3. Added `'/contact-us-2' => '/contact-us/'` to `$redirects` in Theme v4 [`wp-theme/ipobulletin-v4/functions.php`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-theme/ipobulletin-v4/functions.php).
  4. Updated `ipob_hubs_retire_item` in [`wp-plugin/ipob-hubs/includes/retirements.php`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-plugin/ipob-hubs/includes/retirements.php) to support both `post` and `page` types.
- **Verification**: Verified local dev server returns HTTP 301 redirecting `/contact-us-2/` directly to `http://127.0.0.1:8888/contact-us/`.
- **Plugin Distribution**: Bumped version to `1.3.10` and built [`wp-plugin/dist/ipob-hubs-1.3.10.zip`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-plugin/dist/ipob-hubs-1.3.10.zip) (59,951 bytes), mirrored to `for-review/` and `Desktop/1010/`.

---

## 6. Functional & Acceptance Verification

### 6.1 Contact Form Rendering Across 4 Target Pages (Local WP)
| Page Slug | URL | Raw Shortcode Present? | Form Rendered? | Honeypot & Nonce? | Mojibake Present? | Status |
|---|---|---|---|---|---|---|
| `contact-us` | `/contact-us/` | No | Yes | Yes | No | ✓ PASS |
| `contact-us-2` | `/contact-us-2/` | No | Yes | Yes | No | ✓ PASS |
| `about-us` | `/about-us/` | No | Yes | Yes | No | ✓ PASS |
| `corrections-policy` | `/corrections-policy/` | No | Yes | Yes | No | ✓ PASS |

### 6.2 Submission & Security Test
- **Valid Submission**: Triggered HTTP 302 -> `contact=1` -> Success banner displayed without mojibake.
- **Honeypot Rejection**: Tripping `ipob_contact_website` -> Triggered HTTP 302 -> `contact=0` rejection.
- **Rate Limiting**: 5 successive submissions allowed -> 6th submission triggered HTTP 302 -> `contact=rate_limit` -> Rate limit alert displayed.

### 6.3 200-Post Text-Length Acceptance Test
- **Checked Posts**: 200 / 200
- **Passed (>=90% retention)**: 200 / 200
- **Failed (<90% retention)**: 0
- **Pass Rate**: 100.0%
- **Minimum Post Retention**: 100.0%

---

## 7. Deliverables & Artifacts
- **Theme v4 rc13 Zip**: [`wp-plugin/dist/ipobulletin-v4.zip`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/wp-plugin/dist/ipobulletin-v4.zip) (172 KB)
- **Review Copy**: [`h-a-exchange/antigravity-notes/for-review/ipobulletin-v4.zip`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/h-a-exchange/antigravity-notes/for-review/ipobulletin-v4.zip)
- **Desktop Mirror**: `C:\Users\Raj K Verma\Desktop\1010\ipobulletin-v4.zip`
- **Reversion CSV**: [`IMAGE_FIX_LOG_2026-10-19.csv`](file:///C:/Users/Raj%20K%20Verma/.gemini/antigravity/scratch/ipobulletin-automation/h-a-exchange/antigravity-notes/IMAGE_FIX_LOG_2026-10-19.csv)
- **Screenshots**: Labeled with `v4.0.0-rc13` in `screenshots/` directory.

---
**STOPPING FOR CLAUDE'S REVIEW. NO OTHER LIVE CHANGES MADE. NEVER MERGE.**
