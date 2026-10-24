# Patch request: `ipo-bulletin-gcp` must send `lot_size` (Part 9.5)

`api.ipobulletin.com/api/v1/site-bundle` sends `lot_size: null` for every row today, so the site depends on
ipoalerts `minQty` or the exchange scrape to show a lot size. When both are silent the card says "To be announced".

In the bundle builder, for each row add:

```python
lot = (
    ipo.get("lot_size")
    or ipo.get("lotSize")
    or ipo.get("minQty")
    or ipo.get("minimum_lot")
    or ipo.get("board_lot")
)
row["lot_size"] = int(lot) if str(lot or "").strip().isdigit() else None
```

Rules: send an integer when known, **omit the key entirely** when not known (never `0`, never `""`), and keep the
existing `slug` field so the site can match hubs by slug instead of by normalised name.

Verify after deploy: `curl -s https://api.ipobulletin.com/api/v1/site-bundle | jq '.gmp[] | select(.ipo_name|test("Core4")) | .lot_size'`
must print `1200`.
