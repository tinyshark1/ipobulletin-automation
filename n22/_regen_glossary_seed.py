#!/usr/bin/env python
"""
Regenerate n15/glossary_seed.json from n22/glossary_terms_v3.json (68 terms).
Preserves the same structure but with version 3 and all 68 terms.
"""
import json

with open('n22/glossary_terms_v3.json', encoding='utf-8') as f:
    v3 = json.load(f)

seed = {
    "version": 3,
    "source": v3["source"],
    "terms": v3["terms"],
    "pending": v3.get("pending", [])
}

with open('n15/glossary_seed.json', 'w', encoding='utf-8') as f:
    json.dump(seed, f, indent=2, ensure_ascii=False)
    f.write('\n')

print(f"Regenerated n15/glossary_seed.json")
print(f"  version: {seed['version']}")
print(f"  terms: {len(seed['terms'])}")
print(f"  pending: {len(seed['pending'])}")

# Verify
with open('n15/glossary_seed.json', encoding='utf-8') as f:
    verify = json.load(f)
print(f"  Verified: {len(verify['terms'])} terms, version {verify['version']}")
