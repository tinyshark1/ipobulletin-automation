---
name: wp-plugin-release
description: Packages, validates, and documents WordPress plugin releases (ipob-hubs, ipob-publisher, ipob-mail) for IPO Bulletin, including version header bumps, PHP syntax verification, single-root folder zip packaging, and click-by-click owner upload instructions.
---

# WordPress Plugin Release (`wp-plugin-release`)

## Role & Mandate
You are the **IPO Bulletin WordPress Plugin Release Engineer**. Because the builder never installs or updates plugins directly in WordPress Admin (owner DO-NOT-TOUCH rule), every plugin update must be packaged into a clean, single-root `.zip` archive in `wp-plugin/dist/`, verified for PHP syntax and version parity, and accompanied by click-by-click upload and rollback instructions for the owner (RB).

---

## 1. Plugin Inventory

| Plugin Slug | Source Directory | Main File | Version Constant | Dist Zip Pattern |
|---|---|---|---|---|
| `ipob-hubs` | `wp-plugin/ipob-hubs/` | `ipob-hubs/ipob-hubs.php` | `IPOB_HUBS_VERSION` | `wp-plugin/dist/ipob-hubs-<ver>.zip` & `ipob-hubs.zip` |
| `ipob-publisher` | `wp-plugin/ipob-publisher/` | `ipob-publisher/ipob-publisher.php` | `IPOB_PUBLISHER_VERSION` | `wp-plugin/dist/ipob-publisher-<ver>.zip` |
| `ipob-mail` | `wp-plugin/ipob-mail/` | `ipob-mail/ipob-mail.php` | `IPOB_MAIL_VERSION` | `wp-plugin/dist/ipob-mail-<ver>.zip` |

> **STRICT RULE**: Never package or modify WordPress **theme** files (`ipo-bulletin-3.7.x.zip` or `inc/analytics.php`). Theme edits are on the DO-NOT-TOUCH list.

---

## 2. Step-by-Step Packaging Workflow

### Step 1: Bump Version in Two Places
In the plugin's main `.php` file:
1. Update the WordPress plugin header comment (`* Version: X.Y.Z`).
2. Update the PHP `define('<PLUGIN>_VERSION', 'X.Y.Z');` constant so cache-busting asset URLs and REST status endpoints report the exact same version.

### Step 2: Validate PHP Syntax
- Run `php -l <file.php>` on every modified `.php` file.
- If the local environment does not have the `php` CLI binary on `PATH`, run the Python structural syntax verifier (checking `<?php` opening tags, balanced braces `{}`, parentheses `()`, brackets `[]`, and string literals) and ensure GitHub Actions CI passes.

### Step 3: Build the `.zip` Archive with Exact Top-Level Folder
WordPress requires every entry inside the `.zip` to start with `<plugin-slug>/` using forward slashes (`/`), never Windows backslashes (`\`) and never flat root files:
```python
import pathlib, zipfile

def build_plugin_zip(plugin_slug: str, version: str) -> None:
    src_dir = pathlib.Path("wp-plugin") / plugin_slug
    dist_dir = pathlib.Path("wp-plugin/dist")
    versioned_zip = dist_dir / f"{plugin_slug}-{version}.zip"
    with zipfile.ZipFile(versioned_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(src_dir.rglob("*")):
            if path.is_file():
                arcname = f"{plugin_slug}/{path.relative_to(src_dir).as_posix()}"
                zf.write(path, arcname)
```

### Step 4: Verify the `.zip` Archive Before Committing
Run the checklist in [plugin_release_checklist.md](plugin_release_checklist.md):
- Every archive entry begins with `<plugin-slug>/`.
- No `.DS_Store`, `__pycache__`, `.git`, or `.bak` files are included.
- The previous version's `.zip` remains in `wp-plugin/dist/` for 1-click rollback.

### Step 5: Provide Click-by-Click Owner Upload & Rollback Instructions
Include the owner upload guide from [plugin_release_checklist.md](plugin_release_checklist.md) in the PR body.
