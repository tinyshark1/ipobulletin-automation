# IPO Bulletin Mail (`ipob-mail`) — v1.0.0

Small companion plugin for subscriber email sent by the publishing pipeline (`mailer/`).

## What it does
* **Stops the theme's per-post emails.** Replaces the theme's `POST /wp-json/ipob/v1/notify-subscribers`
  (returns `sent: 0`) and blocks any `wp_mail()` whose subject starts with `[IPO Bulletin Alert]`, wherever it
  comes from. Welcome emails and all other mail are untouched. Re-enable with
  `define( 'IPOB_MAIL_THEME_ALERTS', true );` (not recommended).
* **Unsubscribe** at `/email/unsubscribe/?e=…&t=…`: GET shows a confirm button (link scanners can't unsubscribe
  people), POST unsubscribes; `List-Unsubscribe=One-Click` POSTs (RFC 8058, Gmail/Yahoo) get a plain `200 Unsubscribed`.
* **Manage preferences** at `/email/preferences/?e=…&t=…`: status, Unsubscribe / Subscribe again.
  (Instant alerts and the weekly roundup choices come with the next version.)
* Unsubscribed addresses are stored only as SHA-256 hashes (option `ipob_mail_suppressed`); the pipeline reads
  them from `GET /wp-json/ipob/v1/mail-suppressions` (needs `edit_posts`) and skips those readers. Hooks
  `ipob_mail_unsubscribed` / `ipob_mail_resubscribed` fire with the address for the theme to sync its own list.
* `GET /wp-json/ipob/v1/mail-status` (needs `edit_posts`): secret configured?, blocked alert count, unsubscribe count.
* Personal pages are `no-cache`, `noindex` and excluded from LiteSpeed cache; the address is shown masked.

## Install
1. wp-admin → Plugins → Add New → Upload Plugin → `wp-plugin/dist/ipob-mail-1.0.0.zip` → Activate.
2. `wp-config.php`:
   ```php
   define( 'IPOB_MAIL_SECRET', '…' );   // same value as GitHub secret MAIL_LINK_SECRET; 32+ random characters
   ```
3. Purge LiteSpeed cache once.

Links are signed with `HMAC-SHA256(secret, "ipob-mail:" + lowercase email)`, first 32 hex chars, the same as
`mailer/links.py`. Tests: `tests/wp/check_mail.py` (run by `tests/wp/run_local.sh`).
