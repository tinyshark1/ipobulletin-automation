# ipob-site-fixes

`includes/schema-clean.php` (for 1.8.0): render-time JSON-LD clean-up. It removes `hasCredential` and `reviewedBy`
at any depth, sets every `author` to the Organization "Team IPO Bulletin" (`/about-us/`), and leaves unparseable
blocks untouched. No post is edited. Test: `php tests/php/site_fixes_schema_test.php`.

The main plugin file (v1.7: security headers, footer rewrite, nav CSS, image licence JSON-LD, grievance anchor) is
not in this repo yet; 1.8.0 = the live v1.7 file + `require_once __DIR__ . '/includes/schema-clean.php';`.
