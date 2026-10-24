# Permalink migration — runbook for Raj

1. Back up first: your host's one-click backup, or Plugins > UpdraftPlus > Backup now.
2. Install the redirect plugin: Plugins > Add New > Upload > `ipob-permalinks.zip` > Activate.
3. Review the plan: open `n17/permalink_plan.csv` (Hermes generated it — it lists every post's old and new URL).
4. Set the structure: Settings > Permalinks > choose **Custom Structure** > type `/news/%postname%/` > Save Changes.
5. Purge: LiteSpeed Cache > Toolbox > **Purge All**, then **Purge Opcode Cache** if the button is there.
6. Check these 5 URLs:
   - `https://ipobulletin.com/` loads with the new style.
   - One old post URL (from the CSV) now **301s** to its `/news/` URL — no chain, one hop.
   - `/news/core4-engineers-ipo-subscription-status/` returns 200.
   - `/open-ipos/` shows a correct count.
   - A post opens with a clean, short URL and no `%E2%82%B9`.
7. In Google Search Console, resubmit the sitemap (`sitemap.xml`), then watch Coverage for 14 days.
8. Rollback if anything looks wrong: Settings > Permalinks > switch back to the old structure > Save > Purge All.

Watch for 14 days: old URLs must all 301 (the plugin does this); if Search Console shows "Redirect error", tell Hermes the URL.
