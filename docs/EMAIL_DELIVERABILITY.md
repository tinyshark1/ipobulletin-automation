# Email deliverability for ipobulletin.com (SPF, DKIM, DMARC)

## What sends mail from @ipobulletin.com
| Sender | Path | From | When |
|---|---|---|---|
| Publishing pipeline (`mailer/`) | **IONOS SMTP** `smtp.ionos.com:587` (STARTTLS), logged in as `SMTP_USER` | `IPO Bulletin <alerts@ipobulletin.com>`, Reply-To `grievance@ipobulletin.com` | Morning Brief (daily) and, only if `EMAIL_MODE=instant`, per-post alerts |
| Pipeline, later | **Brevo API** (`BREVO_API_KEY`, free tier 300/day) | same From | once the owner switches (`MAIL_TRANSPORT=brevo` or just setting the key) |
| WordPress theme `ipo-bulletin` | `wp_mail()` on the web host (via an SMTP plugin if one is configured, else the host's PHP mail) | as configured in WordPress | welcome emails; its per-post `[IPO Bulletin Alert]` emails are blocked by the `ipob-mail` plugin |

IONOS only accepts a From address that is the SMTP login mailbox or an alias of it, so `SMTP_USER` should be
`alerts@ipobulletin.com` (or make `alerts@` an alias of the login mailbox).

## DNS records (IONOS → Domains & SSL → ipobulletin.com → DNS)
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
  (RFC 8058) on every email, plus visible Unsubscribe / Manage preferences links. The links are signed with
  `MAIL_LINK_SECRET` (GitHub) = `IPOB_MAIL_SECRET` (wp-config.php); the `ipob-mail` plugin handles them.
  A `mailto:` fallback is added only when `MAIL_UNSUBSCRIBE_MAILTO` is set to a mailbox that is actually read.
* Plain-text part, real Reply-To, one message per 2 s, counts-only logs.
* No per-post bursts: `EMAIL_MODE` defaults to `digest`.

## Checks after changing DNS
* `dig +short TXT ipobulletin.com` → one `v=spf1 …` line.
* `dig +short CNAME s1-ionos._domainkey.ipobulletin.com` → `s1.dkim.ionos.com.`
* `dig +short TXT _dmarc.ipobulletin.com`.
* Send a Morning Brief preview to a Gmail address → *Show original* → SPF, DKIM and DMARC all `PASS`.
* Gmail Postmaster Tools (postmaster.google.com): add the domain to watch spam rate (keep it under 0.3 %).
