# IPO Bulletin Publisher Controller (ipob-publisher)

WordPress plugin that lets an administrator start a governed publish run from the WP dashboard or a phone, and
runs a watchdog that dispatches the GitHub publish workflow when the site falls behind its pace.

## Security model (1.3.0)

- **No secret in URLs.** The phone page (`/?ipob_app=1`) only works for a logged-in administrator
  (`manage_options`); anyone else is sent to the WordPress login. A `?key=` in the URL is ignored.
  The page calls the REST API with the WordPress login cookie and a `wp_rest` nonce.
- **`POST /wp-json/ipob-publisher/v1/trigger`** accepts the API key **only** in the `Authorization: Bearer <key>` header
  (or a logged-in administrator). GET requests, `?key=` query strings and body fields are refused.
- **No force.** Every dispatch sends `force=false`, and the workflow default is `false` too, so a topic sent from
  the phone goes through the same pacing, same-company, listed-company and date checks as any other post.
- **`/status` and `/watchdog`** need a logged-in administrator (`manage_options`). The watchdog only runs on
  `POST` with `run=1`.

### iOS Shortcut / external caller

```
POST https://ipobulletin.com/wp-json/ipob-publisher/v1/trigger
Authorization: Bearer <API key from Settings → IPO Publisher>
Content-Type: application/json

{"topic": "optional topic"}
```

## GitHub token

The plugin needs a GitHub token to dispatch `publish.yml`. Use a **fine-grained personal access token**:

| Setting | Value |
|---|---|
| Token type | Fine-grained (not a classic token) |
| Resource owner | `tinyshark1` |
| Repository access | **Only select repositories** → `tinyshark1/ipobulletin-automation` |
| Repository permissions | **Actions: Read and write** (Metadata: Read-only is added automatically). Nothing else. |
| Expiration | **90 days or less** — set a calendar reminder to rotate it |

Prefer storing it in `wp-config.php` rather than the database:

```php
define( 'IPOB_GITHUB_TOKEN', '...' );
```

If the constant is defined, the settings field is ignored. Never paste the token into chat, issues, PRs or URLs.
When rotating: create the new token, update `wp-config.php` (or the settings field), run one trigger to confirm,
then revoke the old token on GitHub.

## Publishing guarantee, layer L2 (1.4.0)

One of three independent publishers (see `docs/publishing-guarantee.md`). Every 5 minutes (WP cron) the observer
looks at the current IST hour's slot. If it has no post and today is below the cap:

- **from :25** it re-dispatches the GitHub run with the fix for the reason GitHub reported: `model=backup` after a
  model error, otherwise `recovery=true`;
- **from :40**, or at once when GitHub can't be reached, it publishes an evergreen IPO guide itself. That uses the
  Gemini key from these settings and only the topics in `data/evergreen-bank.json`. It writes no dates, checks the
  title and slug against existing posts, uses a featured image from the media pool, and files it under IPO Guides.

Shared REST endpoints (administrator application password): `POST /slot-lock` (one layer per slot, about 15 min),
`POST|GET /outcome` (why each layer did or didn't publish), `GET|POST /observer` (decision / run),
`POST /generate-evergreen` (dry run unless `dry_run=0`). The admin page shows a per-layer table for the last slots.
When a slot ends with no post from any layer, the alert email gets one message per gap.

**Media pool:** to choose which images the fallback guides use, add the custom field `_ipob_evergreen_pool` = `1`
to those images. Otherwise a recent post's featured image is reused.

**Real cron:** WP cron only runs on site visits. Set up a server cron (IONOS → Cron Jobs) calling
`https://ipobulletin.com/wp-cron.php?doing_wp_cron` every 5 minutes, and add `define( 'DISABLE_WP_CRON', true );`.

Upload this plugin **after** the `publish.yml` with the `recovery` / `model` / `source` inputs is on `main`. Older
workflows still work: a 422 makes the plugin resend the original inputs.
