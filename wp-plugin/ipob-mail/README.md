# IPO Bulletin Mail (`ipob-mail`) — v1.2.0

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

## Install
Upgrading from 1.0.0 / 1.1.0: upload the new zip and choose "Replace current with uploaded"; settings,
preferences and the unsubscribe list are kept.

1. wp-admin → Plugins → Add New → Upload Plugin → `wp-plugin/dist/ipob-mail-1.2.0.zip` → Activate.
2. Purge LiteSpeed cache once.

Nothing to add to wp-config.php and no GitHub secret to create: the link secret is generated and fetched
automatically. (If `IPOB_MAIL_SECRET` was already defined for 1.0/1.1, it keeps being used; it can stay or be removed
together with the `MAIL_LINK_SECRET` GitHub secret. Removing it changes the secret, so links in emails sent earlier stop
working; readers can still unsubscribe from the next email.)

Links are signed with `HMAC-SHA256(secret, "ipob-mail:" + lowercase email)`, first 32 hex chars, the same as
`mailer/links.py`. Tests: `tests/wp/check_mail.py` (run by `tests/wp/run_local.sh`).
