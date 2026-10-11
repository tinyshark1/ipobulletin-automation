# WordPress Plugin Release Checklist & Owner Upload Guide

## 1. Pre-PR Archive Verification Checklist
- [ ] Main plugin `.php` file header `* Version: X.Y.Z` matches `define('<PLUGIN>_VERSION', 'X.Y.Z')`.
- [ ] PHP syntax validated across all `.php` files inside `wp-plugin/<plugin-slug>/`.
- [ ] Archive `wp-plugin/dist/<plugin-slug>-<version>.zip` uses forward-slash paths (`<plugin-slug>/...`) with exactly one top-level folder (`<plugin-slug>`).
- [ ] Previous release `.zip` is preserved in `wp-plugin/dist/` for instant rollback.

---

## 2. Click-by-Click Owner Upload Instructions (For RB)

1. Download `wp-plugin/dist/<plugin-slug>-<version>.zip` from the repository (or merged branch).
2. Log in to WordPress Admin (`https://ipobulletin.com/wp-admin/`).
3. In the left sidebar, click **Plugins -> Add New Plugin**.
4. Click the **Upload Plugin** button at the top of the page.
5. Click **Choose File**, select `<plugin-slug>-<version>.zip`, and click **Install Now**.
6. On the confirmation screen (*"This plugin is already installed"*), click **Replace current with uploaded**.
7. Clear any page/sitemap cache if prompted.

### How to Roll Back in 30 Seconds
1. Go to **Plugins -> Add New Plugin -> Upload Plugin**.
2. Upload the previous version (`wp-plugin/dist/<plugin-slug>-<previous-version>.zip`) and click **Replace current with uploaded**.
