"""
SEBI Regulatory Compliance & Numeric Factuality Gate (Q6)
Enforces strict verification of numeric claims against official SEBI ICDR regulations:
- Anchor lock-in: 30 days on 50%, 90 days on 50%
- Listing timeline: T+3 working days
- Retail application ceiling: Maximum ₹2,00,000 (₹2 lakh)
- Employee reservation: Maximum 5% of post-issue capital
- Weekend trading: No trading or bidding on Sunday or Saturday
- Price band spread: Cap price <= 1.20 * Floor price (max 20% spread)
- Taxonomy: Educational guides under /ipo-guides/ must never emit company IPO hubs
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

ROOT = Path(__file__).resolve().parent.parent
RULES_PATH = ROOT / "data" / "rules_sebi.json"


class SEBIQualityGate:
    def __init__(self, rules_file: Optional[Path] = None):
        self.rules_file = rules_file or RULES_PATH
        self.rules_data = self._load_rules()
        self.compiled_rules = self._compile_rules()

    def _load_rules(self) -> Dict[str, Any]:
        if not self.rules_file.exists():
            return {"rules": []}
        try:
            with open(self.rules_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[SEBI-GATE] Error loading rules file {self.rules_file}: {e}")
            return {"rules": []}

    def _compile_rules(self) -> List[Dict[str, Any]]:
        compiled = []
        for r in self.rules_data.get("rules", []):
            patterns = [re.compile(p, re.IGNORECASE) for p in r.get("invalid_patterns", [])]
            compiled.append({
                "rule": r,
                "patterns": patterns
            })
        return compiled

    def check_text(self, title: str, content_html: str, category: str = "", metadata: Optional[Dict[str, Any]] = None) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Validates draft text against all SEBI ICDR rules.
        Returns (is_allowed, failure_reason, violated_rule).
        """
        comb = f"{title}\n{content_html}"
        clean_text = re.sub(r"<[^>]+>", " ", comb)
        clean_text = re.sub(r"\s+", " ", clean_text)

        # 1. Regex pattern-based checks for known invalid claims
        for item in self.compiled_rules:
            rule = item["rule"]
            for pat in item["patterns"]:
                match = pat.search(clean_text)
                if match:
                    reason = (
                        f"SEBI Compliance Violation [{rule['rule_id']}]: "
                        f"Found prohibited claim '{match.group(0)}'. "
                        f"Per {rule['source']} ({rule['section']}): {rule['description']}"
                    )
                    return False, reason, rule

        # 2. Strict Numeric Price Band Spread Check (Regulation 127)
        # Search for price band mentions like "Rs 100 to Rs 150" or "₹100 - ₹150"
        price_bands = re.findall(
            r'(?:₹|rs\.?|inr)?\s*(\d{1,5}(?:\.\d+)?)\s*(?:to|-|–)\s*(?:₹|rs\.?|inr)?\s*(\d{1,5}(?:\.\d+)?)\s*(?:per\s*share|price\s*band)?',
            clean_text,
            re.IGNORECASE
        )
        for floor_str, cap_str in price_bands:
            try:
                floor = float(floor_str)
                cap = float(cap_str)
                # Ignore lots, percentages, or inverted bands
                if floor >= 10.0 and cap > floor and cap < floor * 3:
                    spread_pct = ((cap - floor) / floor) * 100.0
                    # If explicitly stated as a price band and spread > 20%
                    if spread_pct > 20.5:
                        # Check if context refers to IPO price band
                        context_window = clean_text[max(0, clean_text.find(floor_str) - 40):clean_text.find(cap_str) + 40]
                        if re.search(r'price\s*band|issue\s*price|floor|cap|bid\s*range', context_window, re.IGNORECASE):
                            reason = (
                                f"SEBI Compliance Violation [SEBI-ICDR-127-PRICE-BAND-SPREAD]: "
                                f"Price band ₹{floor:g} to ₹{cap:g} has a spread of {spread_pct:.1f}%, exceeding the statutory 20% limit. "
                                f"Per SEBI ICDR Regulation 127, Cap Price cannot exceed 120% of Floor Price."
                            )
                            rule_obj = next((r['rule'] for r in self.compiled_rules if r['rule']['rule_id'] == 'SEBI-ICDR-127-PRICE-BAND-SPREAD'), None)
                            return False, reason, rule_obj
            except Exception:
                pass

        # 3. Guide post taxonomy check: guides must never be tagged as company IPO hubs
        if category in ('IPO Guides', 'Guides', 'ipo-guides') or '/ipo-guides/' in (metadata or {}).get('url', ''):
            if metadata and metadata.get('term_taxonomy') == 'ipob_ipo':
                reason = (
                    "SEBI Compliance Violation [SEBI-ICDR-TAXONOMY-NO-GUIDE-HUBS]: "
                    "Educational guide posts under /ipo-guides/ must never create or link to an individual company IPO hub term."
                )
                rule_obj = next((r['rule'] for r in self.compiled_rules if r['rule']['rule_id'] == 'SEBI-ICDR-TAXONOMY-NO-GUIDE-HUBS'), None)
                return False, reason, rule_obj

        # 4. Explicit Anchor Lock-in Tranche Ratio Check (Regulation 253)
        # If text mentions anchor lock-in, ensure if 30 days is cited it specifies 50%
        if re.search(r'\banchor\s*(?:shares?|investors?|quota)?\s*lock-?in\b', clean_text, re.IGNORECASE):
            # Check for invalid single tranche lock-in claims
            if re.search(r'\b(?:all|entire|100%)\s*(?:anchor\s*)?(?:shares?|investors?)\s*(?:are\s*)?locked\s*in\s*for\s*30\s*days\b', clean_text, re.IGNORECASE):
                reason = (
                    "SEBI Compliance Violation [SEBI-ICDR-253-ANCHOR-LOCKIN]: "
                    "Claimed 100% of anchor shares are locked in for 30 days. "
                    "Per SEBI ICDR Regulation 253(1), only 50% is locked for 30 days; the remaining 50% is locked for 90 days."
                )
                rule_obj = next((r['rule'] for r in self.compiled_rules if r['rule']['rule_id'] == 'SEBI-ICDR-253-ANCHOR-LOCKIN'), None)
                return False, reason, rule_obj

        return True, "", None


# Singleton instance
_GATE_INSTANCE: Optional[SEBIQualityGate] = None

def get_sebi_quality_gate() -> SEBIQualityGate:
    global _GATE_INSTANCE
    if _GATE_INSTANCE is None:
        _GATE_INSTANCE = SEBIQualityGate()
    return _GATE_INSTANCE

def verify_sebi_rules(title: str, content_html: str, category: str = "", metadata: Optional[Dict[str, Any]] = None) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Helper entrypoint for pipeline gates."""
    gate = get_sebi_quality_gate()
    return gate.check_text(title, content_html, category, metadata)
