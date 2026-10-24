import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quality.prepublish_gate import near_duplicate, _similarity, _stem, _norm
from content import dedup
from research import evergreen_bank

t1_gmp = "Grey Market Premium: Unofficial Mechanics, Kostak & Sauda Risks Explained"
t2_gmp = "Grey Market Premium: Understanding Kostak & Subject to Sauda Mechanics"

t1_anchor = "Anchor Investor Norms Impact: What Volatility Means for IPO Market"
t2_anchor = "Anchor Investor Lock-In: SEBI's 30/90-Day Rule & Post-Listing Volatility Impact"

print("--- Prepublish Gate ---")
print("GMP sim:", _similarity(_norm(t1_gmp), _norm(t2_gmp)))
print("GMP stem sim:", _similarity(_stem(t1_gmp), _stem(t2_gmp)))
print("GMP near_dup:", near_duplicate(t2_gmp, [t1_gmp]))

print("Anchor sim:", _similarity(_norm(t1_anchor), _norm(t2_anchor)))
print("Anchor stem sim:", _similarity(_stem(t1_anchor), _stem(t2_anchor)))
print("Anchor near_dup:", near_duplicate(t2_anchor, [t1_anchor]))

print("\n--- Evergreen Bank Covered ---")
print("GMP covered (Grey Market Basics):", evergreen_bank.covered("Grey Market Basics", t2_gmp, [t1_gmp], near_duplicate))
print("GMP covered (Kostak / Sauda):", evergreen_bank.covered("Grey Market Premium Mechanics", t2_gmp, [t1_gmp], near_duplicate))
print("Anchor covered (Anchor Investor Portion):", evergreen_bank.covered("Anchor Investor Portion", t2_anchor, [t1_anchor], near_duplicate))
print("Anchor covered (Post-Listing Lock-in Expiry Effects):", evergreen_bank.covered("Post-Listing Lock-in Expiry Effects", t2_anchor, [t1_anchor], near_duplicate))
