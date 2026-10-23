# IPO Bulletin Mail (`ipob-mail`) — v2.0.2

Small companion plugin for subscriber email sent by the publishing pipeline (`mailer/`).

## What it does
* **Stops the theme's per-post emails.** Replaces the theme's `POST /wp-json/ipob/v1/notify-subscribers`
  (returns `sent: 0`) and blocks any `wp_mail()` whose subject starts with `[IPO Bulletin Alert]`, wherever it
  comes from. Welcome emails and all other mail are untouched. Re-enable with
  `define( 'IPOB_MAIL_THEME_ALERTS', true );` (not recommended).
* **Unsubscribe** at `/email/unsubscribe/?e=…&t=…`: GET shows a confirm button (link scanners can't unsubscribe
  people), POST unsubscribes; `List-Unsubscribe=One-Click` POSTs (RFC 8058, Gmail/Yahoo) get a plain `200 Unsubscribed`.
* **Manage preferences** at `/email/preferences/?e=…&t=…`: tick boxes for
  **Morning Brief** (on by default), **IPO alerts** (opens / allotment out / listing day, at most 3 a day, opt-in) and
  **Sunday roundup** (opt-in), plus Unsubscribe from all / Subscribe again. Saving with nothing ticked unsubscribes.
  Choices are stored per SHA-256 hash (option `ipob_mail_prefs`) and served to the pipeline at
  `GET /wp-json/ipob/v1/mail-prefs` (needs `edit_posts`).
* **Alert log** `GET|POST /wp-json/ipob/v1/mail-alert-log` (needs `edit_posts`): today's sent event keys and per-reader
  alert counts (hashes), so the pipeline never repeats an event and never sends a reader more than 3 alerts a day.
* Unsubscribed addresses are stored only as SHA-256 hashes (option `ipob_mail_suppressed`); the pipeline reads
  them from `GET /wp-json/ipob/v1/mail-suppressions` (needs `edit_posts`) and skips those readers. Hooks
  `ipob_mail_unsubscribed` / `ipob_mail_resubscribed` fire with the address for the theme to sync its own list.
* **No manual secret (1.2.0).** The secret that signs unsubscribe / preferences links is generated on first use
  (64 random hex characters, option `ipob_mail_secret`, not autoloaded). The publishing pipeline reads it at run time
  from `GET /wp-json/ipob/v1/mail-secret`, which answers only requests authenticated with an **application
  password** of a user who can `publish_posts` (filter `ipob_mail_secret_capability`); anonymous → 401, cookie
  sessions and lower roles → 403; `Cache-Control: no-store`. Optional override: `define( 'IPOB_MAIL_SECRET', '…' )`
  in wp-config.php (then the GitHub secret `MAIL_LINK_SECRET` should hold the same value).
* `GET /wp-json/ipob/v1/mail-status` (needs `edit_posts`): secret configured and its source (option / constant),
  whether it is autoloaded (it should not be), blocked alert count, unsubscribe count.
* Personal pages are `no-cache`, `noindex` and excluded from LiteSpeed cache; the address is shown masked.

## Newsletter sign-up (2.0.2)

The plugin now owns sign-up end to end; the theme no longer handles the address.

* **One step, no double opt-in (2.0.1).** A valid submit stores the subscriber **confirmed** immediately and sends
  **one** welcome email; the reader lands on `/email/thanks/`. There is no confirmation email and no button to press.
  Old 2.0.0 confirmation links still work: a valid key confirms the pending record and forwards to the same
  thank-you page.
* **Form** — `POST` to `admin-post.php?action=ipob_mail_subscribe` with a honeypot field and **two unticked consent
  boxes**: box 1 (required) covers the Morning Brief, other IPO Bulletin emails and promotions, and references the
  Data Use Notice and Privacy Policy; box 2 (optional) is the partner share/sale consent and never blocks sign-up.
  3 attempts per client IP per hour. The address never appears in a URL: redirects carry only a status code.
* **Why the safeguards stay without double opt-in:** the honeypot and the 3/hour per-IP limit stop scripted bulk
  sign-ups, the cache-safe form token proves the POST came from a rendered form, the suppression list always wins so
  an unsubscribed or bounced address is never re-added, the welcome email carries RFC 8058 one-click unsubscribe
  headers, and a welcome is sent at most once per address per 24 h so nobody can use the form to bomb a stranger's
  inbox. A repeat sign-up by a confirmed address shows the same thank-you page and sends no second email.
* **Cache-safe token, not a nonce.** LiteSpeed serves the footer from page cache, so a `wp_nonce_field` baked into
  cached HTML goes stale and then rejects every visitor. The form instead carries
  `HMAC(secret, "ipob-sub-form:" + UTC day)` and the day is checked against a rolling 7-day window
  (`ipob_mail_sub_form_token()` / `ipob_mail_sub_form_token_valid()`). Honeypot, the per-IP limit and double
  opt-in remain the real protection; the token only stops blind scripted POSTs that never fetched the form.
* **Client IP.** `REMOTE_ADDR` is used whenever it is a public address. Only when it is private/proxy are
  `CF-Connecting-IP` and then the first `X-Forwarded-For` entry considered, and only if they pass
  `filter_var(..., FILTER_VALIDATE_IP)`. A spoofed header on a direct request is ignored, so visitors behind
  LiteSpeed/Cloudflare are not lumped into one shared 3/hour bucket.
* **Store** — custom post type `ipob_subscriber` (`post_title` = address). Meta: `_ipob_sub_status`
  (`pending` → `confirmed`, or `unsubscribed`), `_ipob_consent_text`, `_ipob_consent_version` (`2026-10-24`),
  `_ipob_consent_at` (UTC ISO-8601), `_ipob_consent_source` (`footer-form:<page>`), `_ipob_signup_ip_hash`.
  Records from the old theme (`publish`, no status meta) count as already confirmed.
* **Double opt-in** — a confirmation email with an opaque `?k=<random key>&t=<HMAC>` link (3 days, single use,
  no address inside). GET shows a **Confirm** button; POST activates — link scanners cannot confirm for a reader.
* **Endpoint for the Morning Brief** — `GET /wp-json/ipob/v1/subscribers`, application password + `publish_posts`
  (filter `ipob_mail_subscribers_capability`). Returns only confirmed, non-suppressed addresses as
  `{"subscribers":[{"email":…,"since":…}],"count":N}`. `?count_only=1` returns counts only:
  `{"confirmed":…,"pending":…,"unsubscribed":…,"active":…,"total":…}`. Same counts from the CLI:
  `wp ipob-mail counts` — prints one line, no addresses.
* **Footer** — `patch/theme-footer-4.0.6.patch` replaces the old GET form with `[ipob_mail_signup]` for the next
  theme release. Until that ships, the plugin rewrites that one form block in the rendered page (no theme upload
  needed); delete `ipob_mail_sub_rewrite_form()` after the theme is updated.
* **Wording** — "weekday mornings at about 07:30 IST", matching `morning-brief.yml` (`cron: 0 2 * * *` = 07:30 IST).
  The output rewrite also replaces the old banner fragment `at 8:00 AM IST` when it appears.
* **`/email/thanks/`** — thank-you page served by the plugin inside the theme's header and footer, `noindex`,
  never cached, no address anywhere. Its promise sentence matches the consent boxes ("we send you IPO Bulletin
  emails, and only share your details with partners if you ticked the second box") and links the Data Use Notice.
  A suppressed or unsubscribed address gets a neutral page instead ("Thanks. If this address can receive our emails,
  you will hear from us shortly."), so the page never claims a subscription we will not honour.
* **"While you are here"** on that page is a live `WP_Query` for the three newest published posts (title links); it
  is not sample copy, and the section is skipped when there are no posts.
* **`/email/data-use/`** — the Data Use Notice (version `2026-10-24b`), indexable, short cache, linked from both
  consent sentences and from the welcome email footer. **Needs legal review before the share/sale wording is relied on.**
* **Consent records** — box 1: `_ipob_consent_text` / `_version` (`2026-10-24b`) / `_at` / `_source`. Box 2:
  `_ipob_consent_partners` (`yes`/`no`), `_ipob_consent_partners_text`, `_ipob_consent_partners_at`. Records created
  before 2.0.1 have no partners key, which counts as `no` — the ~4 old subscribers never agreed to partner sharing.
* **Counts** — `?count_only=1` and `wp ipob-mail counts` include `partners_opt_in` (a number only).

Tests: `php wp-plugin/ipob-mail/tests/test-subscribe.php` (120 assertions) and
`php wp-plugin/ipob-mail/tests/test-welcome.php` (21) — no WordPress, no database, no email is sent.

## Install
Upgrading: upload the new zip and choose "Replace current with uploaded"; settings, preferences, the
unsubscribe list and existing subscribers are kept.

**Upload order (WordPress):**

1. `wp-plugin/dist/ipob-mail-2.0.0.zip` → Plugins → Add New → Upload Plugin → **Replace current with uploaded**.
   This is the only upload the newsletter fix needs: it stops the email-in-URL leak, adds the sign-up handler,
   the confirmation email and the endpoint the Morning Brief reads.
2. If (and only if) the theme is being released: `wp-theme` 4.0.6 with `patch/theme-footer-4.0.6.patch` applied —
   Appearance → Themes → Add New → Upload Theme → Activate. Without it the plugin's form replacement keeps working.
3. Purge LiteSpeed cache once.
4. Verify: `GET /wp-json/ipob/v1/subscribers` with the pipeline's application password returns 200 (401 anonymous),
   and `wp ipob-mail counts` prints one line.

Nothing to add to wp-config.php and no GitHub secret to create: the link secret is generated and fetched
automatically. (If `IPOB_MAIL_SECRET` was already defined for 1.0/1.1, it keeps being used; it can stay or be removed
together with the `MAIL_LINK_SECRET` GitHub secret. Removing it changes the secret, so links in emails sent earlier stop
working; readers can still unsubscribe from the next email.)

Nothing to add to wp-config.php and no GitHub secret to create: the link secret is generated and fetched
automatically. (If `IPOB_MAIL_SECRET` was already defined for 1.0/1.1, it keeps being used; it can stay or be removed
together with the `MAIL_LINK_SECRET` GitHub secret. Removing it changes the secret, so links in emails sent earlier stop
working; readers can still unsubscribe from the next email.)

Links are signed with `HMAC-SHA256(secret, "ipob-mail:" + lowercase email)`, first 32 hex chars, the same as
`mailer/links.py`. Tests: `tests/wp/check_mail.py` (run by `tests/wp/run_local.sh`).
