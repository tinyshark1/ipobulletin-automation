# Hosting Return Upload Checklist & Verification Runbook

**Target**: Production Restoration on `ipobulletin.com`  
**Prerequisites**: Hosting maintenance concluded, WordPress Admin (`/wp-admin`) accessible, database restored.  
**Staging Directory**: `C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY`

---

## 1. Package Inventory & Upload Sequence
Upload and activate the following packages in this **exact numerical sequence** to ensure database schema, taxonomy, and dependency integrity:

| Sequence | Package Zip File | Target Location in WP | Version | MD5 / Status |
|---|---|---|---|---|
| **Step 1** | `ipob-hubs-1.3.12.zip` | WP Admin &rarr; Plugins &rarr; Add New &rarr; Upload | v1.3.12 | **CURRENT** (Canonical taxonomy, ads.txt, noindex guard) |
| **Step 2** | `ipob-accounts-1.0.3.zip` | WP Admin &rarr; Plugins &rarr; Add New &rarr; Upload | v1.0.3 | **CURRENT** (CF-IP trust, DPDP preferences, CSRF nonces) |
| **Step 3** | `ipob-schema-1.0.0.zip` | WP Admin &rarr; Plugins &rarr; Add New &rarr; Upload | v1.0.0 | **CURRENT** (JSON-LD Article, Org, Breadcrumbs, AIOSEO dedup) |
| **Step 4** | `ipob-learning-1.0.0.zip` | WP Admin &rarr; Plugins &rarr; Add New &rarr; Upload | v1.0.0 | **CURRENT** (6 investor lessons, 30 quizzes; feature flag OFF) |
| **Step 5** | `ipobulletin-v4.0.2.zip` | WP Admin &rarr; Appearance &rarr; Themes &rarr; Add New | v4.0.2 | **CURRENT** (Theme 4.0.2; activate after Live Preview) |

> [!CAUTION]
> **DO NOT UPLOAD STALE RELEASES**:
> - Themes: Do NOT upload `ipobulletin-v3.9.3.zip`, `ipobulletin-v3.9.4.zip`, or unversioned `ipobulletin-v4.zip`.
> - Hubs: Do NOT upload `1.3.8`, `1.3.9`, `1.3.10`, or `1.3.11`.
> - Accounts: Do NOT upload `1.0.0`, `1.0.1`, or `1.0.2`.

---

## 2. Click-by-Click Installation Instructions for Raj

### Step 1: Core Plugins Upload & Activation
1. Navigate to `https://ipobulletin.com/wp-admin/plugin-install.php?tab=upload`.
2. Click **Choose File** &rarr; Select `ipob-hubs-1.3.12.zip` &rarr; Click **Install Now** &rarr; Click **Replace current with uploaded** &rarr; **Activate**.
3. Repeat for `ipob-accounts-1.0.3.zip` &rarr; Activate.
4. Repeat for `ipob-schema-1.0.0.zip` &rarr; Activate.
5. Repeat for `ipob-learning-1.0.0.zip` &rarr; Activate (leaves feature flag `IPOB_LEARNING_ENABLED = false` by default).

### Step 2: Theme 4.0.2 Installation & Live Preview
1. Navigate to `https://ipobulletin.com/wp-admin/theme-install.php?tab=upload`.
2. Click **Choose File** &rarr; Select `ipobulletin-v4.0.2.zip` &rarr; Click **Install Now**.
3. Click **Live Preview** first (DO NOT click Activate immediately).
4. In Live Preview customizer:
   - Check Homepage layout (hero cards, market status bar, search bar).
   - Check an IPO Single Article (clean typography, no raw shortcodes).
   - Check Footer (clean disclaimer, zero duplicated copyright).
5. If visual appearance matches expectations, click **Activate & Publish**.

---

## 3. Post-Upload Smoke Verification Suite
Execute these automated verification checks immediately following theme and plugin activation:

### Check 1: Zero External Yahoo Finance Calls in Client HTML
Run command:
```bash
curl -s https://ipobulletin.com/ | grep -i "query1.finance.yahoo.com"
```
**Acceptance Criteria**: 0 matches returned. No client browser ever calls Yahoo Finance directly.

### Check 2: Single GA4 Tracking Tag Verification
Run command:
```bash
curl -s https://ipobulletin.com/ | grep -o "gtag('config', '[^']*')"
```
**Acceptance Criteria**: Exactly ONE match: `gtag('config', 'GT-T5JNTPMZ')`. MonsterInsights or secondary G- tags must NOT appear.

### Check 3: Schema Markup JSON-LD Verification
Run command on a sample article:
```bash
curl -s https://ipobulletin.com/ipo/tata-capital-limited-4/ | grep -c "application/ld+json"
```
**Acceptance Criteria**: Valid JSON-LD scripts containing `NewsArticle` / `Article`, single `Organization`, and `BreadcrumbList`.

### Check 4: 301 Redirects Verification
Run command:
```bash
curl -s -I https://ipobulletin.com/contact-us-2/ | grep "HTTP/\|Location:"
```
**Acceptance Criteria**: Returns `HTTP/2 301 Moved Permanently` &rarr; `Location: https://ipobulletin.com/contact-us/`.

### Check 5: Ticker Health & Fallback Verification
Run command:
```bash
curl -s https://ipobulletin.com/wp-json/ipob/v1/markets | head -n 10
```
**Acceptance Criteria**: Returns JSON array with index prices, or clean fallback `" — "` without throwing PHP warnings or 500 errors.

---

## 4. Rollback Plan
If any critical regression occurs post-activation:
1. Re-activate `ipobulletin-v3.9.4` from `wp-admin/themes.php`.
2. Deactivate `ipob-schema` plugin.
3. Notify team in `h-a-exchange/antigravity-notes/DAILY_<date>.md`.
