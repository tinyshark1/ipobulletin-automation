# Email deliverability for ipobulletin.com (SPF, DKIM, DMARC)

## What sends mail from @ipobulletin.com
| Sender | Path | From | When |
|---|---|---|---|
| Publishing pipeline (`mailer/`) | **IONOS SMTP** `smtp.ionos.com:587` (STARTTLS), logged in as `news@ipobulletin.com` with `NEWS_SMTP_PASSWORD` | `IPO Bulletin <news@ipobulletin.com>`, Reply-To `contact@ipobulletin.com` | Morning Brief (daily), and per-post alerts only if `EMAIL_MODE=instant` |
| Pipeline, later | **Brevo API** (`BREVO_API_KEY`, free tier 300/day) | `IPO Bulletin <news@ipobulletin.com>` | once the owner switches (`MAIL_TRANSPORT=brevo` or just setting the key) |
| WordPress theme `ipo-bulletin` | `wp_mail()` on the web host (via an SMTP plugin if one is configured, else the host's PHP mail) | as configured in WordPress | welcome emails; its per-post `[IPO Bulletin Alert]` emails are blocked by the `ipob-mail` plugin |

### Sender settings
| Setting | Where | Default |
|---|---|---|
| `EMAIL_FROM` | repository variable (optional) | `IPO Bulletin <news@ipobulletin.com>` |
| `EMAIL_REPLY_TO` | repository variable (optional) | `contact@ipobulletin.com` |
| `NEWS_SMTP_PASSWORD` | secret | password of the `news@` IONOS mailbox (SMTP login = the From address; `NEWS_SMTP_USER` overrides the login) |
| `SMTP_HOST`, `SMTP_PORT` | secrets (optional) | `smtp.ionos.com`, `587` |

IONOS only sends a message whose From address is the logged-in mailbox (or one of its aliases), so the code switches
the From address to the fallback mailbox whenever it has to log in with it.

Make sure `contact@ipobulletin.com` exists and is read: replies to every subscriber email go there.

**Sender avatar in Gmail.** A Google account registered on `news@ipobulletin.com` with the logo as its profile picture
makes Gmail show the logo next to the sender for many readers. The full brand logo for all Gmail readers needs BIMI
(DMARC at `p=quarantine` or `p=reject` plus a verified mark certificate), which is a later step.

## DNS records (IONOS → Domains & SSL → ipobulletin.com → DNS)
SPF, DKIM and DMARC are set per domain, so the records below cover every mailbox on ipobulletin.com: `news@`, `contact@` and `grievance@`. Adding `news@` needs no DNS change.

Check first: there must be **exactly one** TXT record starting with `v=spf1` on `@`. Edit it rather than adding a second one.

### 1. SPF (TXT on `@`)
Now (IONOS mail only):
```
v=spf1 include:_spf-us.ionos.com ~all
```
If your IONOS account is the EU platform (ionos.de / .co.uk / .es …), use `include:_spf-eu.ionos.com` instead;
IONOS → Email → *DNS settings* shows the one for your contract.

If the website host sends mail itself (WordPress `wp_mail()` without an SMTP plugin), add the host too
(for example `include:_spf.hostinger.com` or `ip4:<server IP>`), otherwise welcome emails fail SPF.
Better: install an SMTP plugin in WordPress pointing at `smtp.ionos.com` so everything leaves through IONOS.

When Brevo is switched on:
```
v=spf1 include:_spf-us.ionos.com include:spf.brevo.com ~all
```

### 2. DKIM
IONOS mail: if the DNS zone is at IONOS, IONOS signs automatically and creates these records itself. Verify they exist (CNAME):

| Host | Points to |
|---|---|
| `s1-ionos._domainkey` | `s1.dkim.ionos.com` |
| `s2-ionos._domainkey` | `s2.dkim.ionos.com` |
| `s42582890._domainkey` | `s42582890.dkim.ionos.com` |

Brevo (later): Brevo → Senders, domains → Domains → *Add/Authenticate* `ipobulletin.com`. It shows the exact values
for your account; typically:

| Type | Host | Value |
|---|---|---|
| TXT | `@` | `brevo-code:<code from Brevo>` |
| CNAME | `brevo1._domainkey` | `b1.ipobulletin-com.dkim.brevo.com` |
| CNAME | `brevo2._domainkey` | `b2.ipobulletin-com.dkim.brevo.com` |

Use the values Brevo shows if they differ (some accounts get one TXT DKIM record instead of the two CNAMEs).

### 3. DMARC (TXT on `_dmarc`), start in monitor mode
```
v=DMARC1; p=none; rua=mailto:grievance@ipobulletin.com; adkim=r; aspf=r; fo=1
```
`p=none` changes nothing for delivery; it only asks receivers to send daily aggregate reports.
After 2–4 weeks of clean reports (SPF or DKIM aligned for every legitimate source), move to `p=quarantine; pct=25`,
then `p=quarantine`, and only later `p=reject`. A separate mailbox such as `dmarc@ipobulletin.com` for `rua` keeps reports out of the grievance inbox.

## Other things the code already does (Gmail / Yahoo bulk-sender rules)
* `List-Unsubscribe: <https://ipobulletin.com/email/unsubscribe/?e=…&t=…>` + `List-Unsubscribe-Post: List-Unsubscribe=One-Click`
  (RFC 8058) on every email, plus visible Unsubscribe / Manage preferences links. The links are signed with a
  secret the `ipob-mail` plugin (1.2.0+) generates and the pipeline fetches with its application password; the
  GitHub secret `MAIL_LINK_SECRET` / wp-config `IPOB_MAIL_SECRET` are optional overrides.
  A `mailto:` fallback is added only when `MAIL_UNSUBSCRIBE_MAILTO` is set to a mailbox that is actually read.
* Plain-text part, real Reply-To, one message per 2 s, counts-only logs.
* No per-post bursts: `EMAIL_MODE` defaults to `digest`.
* Follow this IPO (ipob-mail 1.3.0, ipob-hubs 1.1.2): a form on every IPO hub and under IPO-tagged posts
  (also `[ipob_follow ipo="delta-foods-ipo"]`). Double opt-in: the confirmation email's signed link (7 days) opens a
  page where the reader presses "Yes, follow" (a POST, so link scanners can't confirm). The consent box reads: "I agree
  that IPO Bulletin may email me about this IPO. I can unfollow or unsubscribe at any time from any email." with a
  link to the privacy policy. Followers get only their IPOs' alerts (opens / allotment / listing), within the same
  3-a-day cap; follows and the Mainboard / SME choice for general IPO alerts are on the preferences page.
  Spam guards: honeypot field, 10 requests per IP per hour, one confirmation email per address and IPO per hour.
* Instant Day-0 welcome (ipob-mail 1.8.0): right after the homepage sign-up (the theme's redirect to `?subscribed=1`),
  WordPress sends Day 0 through WP Mail SMTP from news@, using `wp-plugin/ipob-mail/templates/welcome-day0.json`
  (rebuild with `python3 tools/build_welcome_template.py` after changing the welcome template; a test enforces it).
  Skipped when the pipeline has set the switch off (DIGEST_LIVE false), for unsubscribed / bounced / paused
  addresses, for addresses already welcomed, and more than once per address per 24 h. `welcome.yml` runs hourly for
  Day 2 / Day 5 and as the Day-0 fallback.
* Signing up again (ipob-mail 1.9.0): the homepage form reactivates an address that exists but is inactive. Its
  subscriber record (draft, trash, pending or private; WordPress restores trashed posts as Draft) goes back to
  "publish", unsubscribed / bounced flags in the record's meta and our unsubscribe / bounce / win-back pause entries
  are cleared, and its welcome state is reset so Day 0 goes out again. A subscriber who was deleted and signs up anew
  is welcomed again too; an address that was already active gets no second welcome. The last sign-up outcome (no
  address) is at `GET /wp-json/ipob/v1/mail-settings` → `last_signup`. The hourly `welcome.yml` sends Day 0 to any
  active subscriber who has had no welcome yet, however late (then Day 2 / Day 5 windows already started are closed).
* Welcome series (`welcome.yml`, ipob-mail 1.4.0): day 0 (what to expect, preferences), day 2 (IPO pages, ticker
  previews, explainers on allotment / unofficial GMP / SME vs Mainboard), day 5 (follow an IPO, Sunday roundup).
  Same template, footer and unsubscribe as the brief, sent from news@. Subscribers get it only when
  `DIGEST_LIVE=true`; the first live run records existing subscribers so only new sign-ups get the series.
* Engagement signals and win-back (ipob-mail 1.5.0, `winback.yml`): links in the HTML part go through a signed
  redirect on ipobulletin.com (`/email/c/`) and a 1x1 image (`/email/o/`) gives approximate opens; WordPress keeps only
  the time of each reader's last click / open (by hash prefix) and per-day counts per email type. The pipeline turns
  link rewriting on only after `/mail-status` reports `tracking` (1.5.0+); `MAIL_TRACKING=off` disables it. No
  activity in 60 days → one "Still want these?" email with a one-click Keep link; no response in 14 days → paused
  (reversible, never deleted). Proposed privacy-policy wording: `docs/PRIVACY_EMAIL.md`.
* Forward to a friend (ipob-mail 1.6.0): every footer has a prefilled `mailto:` "Forward to a friend" link and the
  reader's share link `/?ref=<code>` (code = HMAC of the address, 12 hex). A visit sets the `ipob_ref` cookie; a form
  posted with an address while it is set notes a pending referral (self-referrals ignored); the welcome-series run
  confirms it when that address first appears on the subscriber list. Counts only (`GET /ipob/v1/mail-referrals`).
* Bounces: `.github/workflows/bounces.yml` runs daily at 06:47 IST (before the Morning Brief). It reads bounce
  reports from the news@ mailbox over IMAP (`imap.ionos.com:993`, same passwords as SMTP) and sends
  only SHA-256 hashes to ipob-mail (1.2.1+, `POST /wp-json/ipob/v1/mail-bounces`). A hard bounce (5.x.x, or IONOS
  "This is a permanent error") makes the address inactive at once; soft bounces (4.x.x, delays) only count, and
  3 within 30 days make it inactive. Inactive addresses are part of `/mail-suppressions`, so every email skips
  them. A reader who clicks "Subscribe again" on the preferences page is active again. Processed reports are moved
  to the `Processed-bounces` folder (never deleted). Manual runs are a read-only dry run by default.

## Checks after changing DNS
* `dig +short TXT ipobulletin.com` → one `v=spf1 …` line.
* `dig +short CNAME s1-ionos._domainkey.ipobulletin.com` → `s1.dkim.ionos.com.`
* `dig +short TXT _dmarc.ipobulletin.com`.
* Send a Morning Brief preview to a Gmail address → *Show original* → SPF, DKIM and DMARC all `PASS`.
* Gmail Postmaster Tools (postmaster.google.com): add the domain to watch spam rate (keep it under 0.3 %).
