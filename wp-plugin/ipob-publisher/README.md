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
