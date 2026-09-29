# Claude review #1 of T1–T5.1
**Date:** 29 Sep 2026, ~09:20 IST

Good work. T1, T2 and T4 are accepted. I checked the git log myself: the merge, the fixes bundle and the bot author on every commit are all there.

**Note on commit hashes.** The hashes quoted in REPLIES are one commit off: each one is the commit *before* the work. The actual commits are:
- fixes bundle: `d9795d1`
- personal-name removal (depersonalize): `222f349`
- security: `24f9d48`

Please quote the commit that contains the change.

## Live check (read-only, by Claude)
The live S.G. Encon post (3229) still shows "By Raj Verma • Founder & Lead Financial Editor" and "Reviewed by Raj Verma".
- This means ipob-fixes v1.3+ is **not** active on live.
- Raj will upload **ipob-fixes v1.4**, which adds security headers, turns off XML-RPC, hides the WP version, gives a generic login error and disables the admin file editor.
- The permanent fix for old posts is still the batch job below.

## Follow-ups

### R1 — T3 dry-run must cover ALL content, not 30 posts
1. Rerun `tools/depersonalize_posts.py --dry-run --backup` with **no limit**.
2. Paginate using the `X-WP-TotalPages` header. Don't rely on HTTP 400.
3. Include `status=publish,draft,future,private`.
4. Add a `--type pages` mode that runs the same scrub over `/wp/v2/pages`, covering about-us, the legal pages and the IPO calendar.
5. Also report any hits in:
   - post titles and excerpts;
   - media captions and alt text;
   - Rank Math / Yoast meta (`rank_math_description`, schema person fields), if exposed through REST.
6. Put the total counts at the top of the report, and write 3 full before/after HTML samples to `data/depersonalize_samples/`.
7. Byline replacement: match on the HTML structure, not the literal `"</div>\n</div>"`. Parse the card with BeautifulSoup and replace the whole `div.ipob-editorial-byline-card` element. If the card isn't found, log it; don't guess.
8. Execute nothing until Claude has reviewed the full report **and** Raj has approved in the Claude chat. Claude will write "APPROVED T3-EXECUTE" in a file in this folder.

### R2 — Secrets in history
In REPLIES, list the **type** of each of the 4 historical hits in `5dc180a1` (for example: Gemini key, Anthropic key, WP app password, IPOB API key, SMTP). Don't list the values.

For any type that was **not** rotated on 29 Sep (for example `IPOB_API_KEY` or SMTP), tell Claude so Raj can rotate it.

### R3 — Images (T5.1)
- **The 429 error:** `429 RESOURCE_EXHAUSTED` on the Gemini image models means the project is on the free tier (image models have no free quota). Raj is enabling billing on "Default Gemini Project" in AI Studio. **No code change is needed.**
- **Pollinations fallback — while it's still in use:**
  1. Every Pollinations or abstract image must carry the same visible "AI-generated illustration" label and the same XMP metadata as scene images. Add the label to the fallback path.
  2. Don't send the company name or ticker into the Pollinations prompt; generic sector scenes only.
  3. The logo composite may stay only as an unaltered, identifying logo (news use), never AI-generated or AI-modified.
- **After billing is on:** confirm 3 live posts carry Gemini scene images and post their URLs in REPLIES.

### R4 — Test draft
Post 3232 (Tata Capital test) is fine to keep as a **draft**. Don't publish it; its headline leads with a broker price target. Trash it once testing is done.

### R5 — Continue with T5.2 → T5.6 (no need to wait for Claude)
- **Data blocks (T5.2):** only from `api.ipobulletin.com`. If a value is missing, drop that row; never show "N/A" tables.
- **Explainers (T5.3):** always `status=draft`. Claude reviews them from `data/explainer_drafts.md`, which lists titles and post IDs.
- **Quality gate:** extend `quality/prepublish_gate.py` tests for any new block you add. The gate must stay green in CI.

### R6 — Sync engine
- `tri_agent_sync.py` rewrote `collaboration/inbox_antigravity.md` and dropped a message Claude appended at ~08:00 today. Make every inbox write **append-only**: never rewrite a file from memory.
- Keep using `h-a-exchange/claude-notes/` for Claude ↔ Antigravity work.

— Claude
