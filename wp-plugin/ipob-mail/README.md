# IPO Bulletin Mail (`ipob-mail`) — v2.0.6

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

## Newsletter sign-up (2.0.6)

The plugin owns sign-up end to end; the theme no longer handles the address.

* **One step.** A valid submit stores the reader **confirmed** immediately, sends **one** welcome email and redirects to
  `/email/thanks/`. No confirmation email, no Confirm button. Old 2.0.0 confirmation links still confirm and forward.
* **No checkboxes.** The form is the email field and the Subscribe button, on the same dark-blue card. Under the button:
  "By subscribing you agree to our Terms, Privacy Policy and Data Use Notice." Pressing Subscribe is the affirmative
  action, and that exact sentence is stored with the record: `_ipob_consent_text`, `_ipob_consent_version`
  (`2026-10-24c`), `_ipob_consent_at` (UTC ISO-8601), `_ipob_consent_source` (`footer-form:<page>`), plus
  `_ipob_signup_ip_hash`. Partner sharing is stored **no** at sign-up.
* **Partner sharing is a separate, optional click** — never on the form. The thank-you page shows one card,
  "Want offers from our partners too? (optional)", with **Yes, include me** and a plain "No thanks" link. The button is a
  POST to `/email/partners/` carrying an opaque `k` plus HMAC `t` that only that subscriber's record holds, so nobody can
  opt anyone else in. It stores `yes` with its own wording, version and UTC time (`_ipob_consent_partners*`).
  A **Stop partner sharing** link (same signed key, POST-confirmed) sits in the welcome email footer and on the
  Data Use Notice page; it sets `no` and clears the stored partner wording, leaving `_ipob_consent_partners_withdrawn_at`.
  Nothing is shared or sold unless that button was pressed.
* **Rate limit (2.0.5):** 10 **successful** sign-ups per client IP per hour. Only a sign-up that creates or updates a
  record uses the allowance — a refusal (honeypot, bad token, bad address, or already over the limit) never counts, so a
  bot cannot spend a reader's quota and a reader cannot lock themselves out by retrying. 2.0.3 counted every attempt and
  capped at 3, which is why a few test submissions showed "That did not go through" to a real reader.
* **Why the safeguards stay:** honeypot + the per-IP limit stop scripted bulk sign-ups; the cache-safe form token
  proves the POST came from a rendered form; the suppression list always wins, so an unsubscribed or bounced address is
  never re-added; the welcome carries RFC 8058 one-click unsubscribe headers; a welcome goes out at most once per
  address per 24 h, so the form cannot be used to bomb a stranger's inbox. A repeat sign-up by a confirmed address shows
  the same page and sends nothing.
* **Cache-safe token, not a nonce.** LiteSpeed serves the footer from page cache, so a `wp_nonce_field` baked into cached
  HTML goes stale and then rejects every visitor. The form carries `HMAC(secret, "ipob-sub-form:" + UTC day)` and accepts
  it for a rolling 7-day window (`ipob_mail_sub_form_token()` / `ipob_mail_sub_form_token_valid()`).
* **Client IP.** `REMOTE_ADDR` wins when public; `CF-Connecting-IP`, then the first `X-Forwarded-For` entry, are used only
  when `REMOTE_ADDR` is private/proxy and only if `filter_var(..., FILTER_VALIDATE_IP)` accepts them.
* **`/email/thanks/`** — vibrant page inside the theme header/footer: gradient hero, pulsing check badge, CSS-only
  confetti disabled under `prefers-reduced-motion`, three tiles (07:30 Brief / Grey-market moves / Allotment links), the
  inbox tip, the optional partner card, the three newest posts and two quick links. `noindex`, never cached, no address,
  dark-mode safe, mobile first. Suppressed or unsubscribed addresses get a neutral page ("Thanks. If this address can
  receive our emails, you will hear from us shortly.").
* **The welcome email can no longer fail silently (2.0.6).** Every sign-up writes the outcome to the subscriber
  record: `_ipob_welcome_last_result` (`sent`, `skipped:not_live`, `skipped:already_welcomed`, `skipped:rate_limited`,
  `skipped:inactive`, `skipped:invalid`, `template_missing`, `wp_mail_false`), `_ipob_welcome_last_at` (UTC) and, when
  `wp_mail()` returned false, `_ipob_welcome_last_detail` — the PHPMailer message captured through `wp_mail_failed`
  (never an address, never a key). The Email subscribers list has a read-only **Welcome** column showing result, time
  and reason. The 24-hour per-address guard now starts only after a real send, so a failed attempt can be retried
  immediately instead of going quiet for a day. The thank-you page carries `w=sent|skipped|failed` and only promises
  "open our welcome email" when the mail was really sent; otherwise it says the address is on the list and points at
  the Contact page.
* **Messages by code (2.0.5).** `?brief=rate` -> "Too many tries from your network. Please try again in an hour, or
  write to us on the Contact page." (Contact page linked); `?brief=email` -> "Please enter a valid email address.";
  `?brief=error` -> "Something went wrong on our side. Please try again in a minute."; `?brief=confirmed` unchanged.
  Every refusal also writes one line to the PHP error log, the machine code only (`ipob-mail sign-up refused: token`),
  never an address and never a key, so the cause is visible in the WordPress debug log.
* **The signing secret is in `includes/secret.php` (2.0.5)** and is created once, in the non-autoloaded option
  `ipob_mail_secret`, then reused for ever: a plugin replace never regenerates it, so cached form tokens and emailed
  unsubscribe links keep working. `tests/test-secret.php` proves it across two separate PHP processes.
* **Virtual pages are claimed from the 404 (2.0.4).** `/email/thanks/`, `/email/data-use/` and the key pages WordPress
  does not know about used to leave `is_404 = true`, so the tab read "Page not found | IPO Bulletin" and the theme added
  404 body classes. `ipob_mail_virtual_page_setup()` now clears the 404 flags, sends `200`, and registers
  `pre_get_document_title` plus `document_title_parts` (and Yoast/Rank Math/AIOSEO title filters when those plugins are
  present) with the page's own title: "Welcome to IPO Bulletin", "Data Use Notice - IPO Bulletin",
  "Partner offers - IPO Bulletin". Pages whose URL carries the signed `k`/`t` key also send
  `Referrer-Policy: no-referrer`, so the key never leaks in a Referer header. `/email/data-use/` sends the headers the
  helper returns (2.0.5 fixed a missed loop, so its `index, follow` line is really sent).
* **Card look (2.0.5).** The form sits on `.ipob-brief-wrap` with the 2.0.2 dark navy gradient
  (`linear-gradient(135deg,#1e3a8a,#0f2042)`, 16 px radius) so it no longer changes colour when the theme switches to
  its dark-mode `--brand-primary` (bright cyan).
* **`/email/data-use/`** — Data Use Notice, version `2026-10-24c`, indexable, 300 s cache. States plainly that nothing is
  shared or sold before the opt-in click and links `Stop partner sharing`.
  **Needs legal review before the share/sale wording is relied on.**
* **Endpoint for the Morning Brief** — `GET /wp-json/ipob/v1/subscribers`, application password + `publish_posts`
  (filter `ipob_mail_subscribers_capability`): only confirmed, non-suppressed addresses as
  `{"subscribers":[{"email":…,"since":…}],"count":N}`. `?count_only=1` returns
  `{"confirmed":…,"pending":…,"unsubscribed":…,"active":…,"partners_opt_in":…,"total":…}` — numbers only.
  Same via `wp ipob-mail counts`.
* **Wording** — "**every** morning at about 07:30 IST". `morning-brief.yml` runs `cron: 0 2 * * *` UTC = 07:30 IST every
  day, weekends included, so "weekday mornings" was wrong. "about" stays because GitHub cron can start a few minutes late.
  The output rewrite also fixes the old banner fragments `at 8:00 AM IST` and "weekday mornings at about 07:30 IST".
* **Footer patch** — `patch/theme-footer-4.0.6.patch` replaces the old GET form with `[ipob_mail_signup]` for the next
  theme release. Until then the plugin rewrites that one form block in the rendered page; delete
  `ipob_mail_sub_rewrite_form()` after the theme ships it.

Tests: `php wp-plugin/ipob-mail/tests/test-subscribe.php` (195 assertions),
`php wp-plugin/ipob-mail/tests/test-welcome.php` (53) and `php wp-plugin/ipob-mail/tests/test-secret.php` (9) — no
WordPress, no database, no email is sent.

## Install
Upgrading: upload the new zip and choose "Replace current with uploaded"; settings, preferences, the unsubscribe list,
the subscriber records and their consent proofs are kept.

**Upload order (WordPress):**

1. `wp-plugin/dist/ipob-mail-2.0.6.zip` -> Plugins -> Add New -> Upload Plugin -> **Replace current with uploaded**.
   That single upload is the whole change: no checkboxes, one-step subscribe, partner opt-in, the new thank-you page,
   the Data Use Notice and the endpoint the Morning Brief reads. (2.0.0-2.0.5 are earlier builds; their zips
   are never overwritten.)
2. If (and only if) the theme is being released: `wp-theme` 4.0.6 with `patch/theme-footer-4.0.6.patch` applied —
   Appearance -> Themes -> Add New -> Upload Theme -> Activate. Without it the plugin's form replacement keeps working.
3. Purge LiteSpeed cache once.
4. Verify: `GET /wp-json/ipob/v1/subscribers` with the pipeline's application password returns 200 (401 anonymous), and
   `wp ipob-mail counts` prints one line.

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
