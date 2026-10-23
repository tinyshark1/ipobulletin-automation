# ipo-bulletin-gcp: put lot_size in the site bundle (written instruction, not applied)

The theme patch `theme-ipo-card-data.patch` already recovers the lot size from the NSE+BSE exchange feed
(`lotSize` 12 for Jio Platforms, 21 for Paras Healthcare on 24 Oct 2026). This is the matching change in the
separate API repo so the bundle itself stops shipping `"lot_size": null`; apply it there, where I have no branch.

## Where

The builder that writes `GET /api/v1/site-bundle` (the file that assembles the `gmp[]`, `upcoming[]` and
`allotment[]` arrays from the `ipo` table).

## What

1. In the loop that builds each `gmp[]` / `upcoming[]` row, read the issue's lot size from the same source the
   row's other facts come from (`ipo.lot_size`, else `ipo.lotSize`, else `ipo.min_qty`), and emit it:

   ```python
   def lot_of(ipo):
       for f in ("lot_size", "lotSize", "min_qty", "minQty"):
           v = ipo.get(f)
           if v not in (None, "", 0):
               try:
                   n = int(float(str(v).replace(",", "")))
                   if n > 0:
                       return n
               except ValueError:
                   pass
       return None

   row["lot_size"] = lot_of(ipo)
   ```

2. Do the same for `gmp_pct`, which the theme patch reads as `percent` (it is already present for Jio — 23.1 —
   but not for every row).
3. Keep the field name `lot_size` in both `gmp[]` and `upcoming[]`; the theme looks in both.

## Why it matters

With this, the bundle alone answers both numbers, and the theme no longer depends on the GitHub exchange feed
being reachable. Without it, the theme patch still works through that feed, and the card says
"Lot size: to be announced" only when no source has the number.
