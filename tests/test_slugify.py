#!/usr/bin/env python3
"""P4 tests: 25 real titles from the live sitemap, plus the rule checks."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from slugify import slugify  # noqa: E402

TITLES = [
    "Ravita Engg IPO price band ₹105 to ₹112",
    "Core4 Engineers IPO subscription status day 2",
    "NSE network security review brokers",
    "BSE market sell off equities slump",
    "Jio Platforms IPO GMP today",
    "Paras Healthcare IPO allotment status",
    "Upcoming IPO list 2026 Mainboard SME",
    "Acme Universal IPO review strengths risks",
    "Sahajanand Medical Technologies DRHP filed",
    "Bombay Coated & Special Steels IPO dates price band lot size",
    "Ajwa Projects SME IPO opens 26 Oct 2026",
    "Wiscon Enviro IPO GMP and subscription",
    "Carver Roboweld IPO listing date",
    "Tonbo Imaging IPO anchor investor details",
    "Zetwerk Manufacturing IPO RHP filed with SEBI",
    "Bonfiglioli India IPO basis of allotment",
    "SFC Environmental IPO refund credit of shares",
    "MK Sons IPO grey market premium live",
    "Eaaa India Alternatives IPO RHP TBA update",
    "BLS Polymers IPO financials objects of the issue",
    "Core4 Engineers Limited IPO how to apply ASBA UPI",
    "Paras Healthcare IPO listing gain analysis",
    "Jio Platforms IPO cut-off price explained",
    "Acme Universal IPO minimum investment lot size",
    "Ravita Engineering IPO oversubscription 4x retail NII QIB",
]

checks = 0
fails = 0
for title in TITLES:
    used = set()
    slug, rule = slugify(title, 0, used)
    checks += 1
    ok = True
    if not slug or slug != slug.lower():
        ok = False
    if len(slug) > 60:
        ok = False
    if any(ch in slug for ch in ("₹", "%", "&", " ", "_")):
        ok = False
    if slug.count("-") >= 6:
        ok = False  # more than 6 words
    if not ok:
        fails += 1
        print(f"FAIL {title!r} -> {slug!r} ({rule})")
    else:
        print(f"PASS {slug!r} ({rule})")

# the rupee sign becomes 'rs'
s, r = slugify("Ravita Engg IPO ₹105 to ₹112", used=set())
checks += 1
if "rs" in s and "105" not in s.split("-")[-1]:
    print("PASS rupee -> rs, trailing number dropped")
else:
    fails += 1
    print(f"FAIL rupee rule: {s!r}")

# no duplicate within one run
used = set()
s1, _ = slugify("Same Company Name Here", 1, used)
s2, _ = slugify("Same Company Name Here", 2, used)
checks += 1
if s1 != s2:
    print("PASS duplicates get disambiguated")
else:
    fails += 1
    print(f"FAIL duplicate: {s1} == {s2}")

print(f"\n{checks} checks, {fails} failures")
sys.exit(1 if fails else 0)
