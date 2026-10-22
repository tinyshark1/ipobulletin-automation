"""
Unit tests for Q8: Weekly Member IPO Brief Generator (Offline Prototype).
Verifies:
1. Feature flag defaults to OFF (WEEKLY_BRIEF_ENABLED=0).
2. Offline generation from site-bundle produces valid HTML and Plain Text.
3. Mandatory statutory labels: 'estimate' for allotment, 'unofficial' for GMP.
4. No investment advice / SEBI disclaimer present.
5. 1-click unsubscribe and DPDP 2023 compliance footer.
6. Graceful handling of empty or missing sections.
"""
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from mailer.weekly_brief_generator import (
    DEFAULT_SAMPLE_BUNDLE,
    STATUTORY_ALLOTMENT_DISCLAIMER,
    STATUTORY_GMP_DISCLAIMER,
    STATUTORY_NON_ADVICE_DISCLAIMER,
    extract_weekly_data,
    generate_weekly_brief,
    is_weekly_brief_enabled,
    load_site_bundle,
)


class TestWeeklyBriefGenerator(unittest.TestCase):

    def test_feature_flag_default_off(self):
        """Feature flag must default to OFF unless explicitly set."""
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(is_weekly_brief_enabled())

        with patch.dict(os.environ, {"WEEKLY_BRIEF_ENABLED": "0"}):
            self.assertFalse(is_weekly_brief_enabled())

        with patch.dict(os.environ, {"WEEKLY_BRIEF_ENABLED": "1"}):
            self.assertTrue(is_weekly_brief_enabled())

    def test_production_dispatch_blocked_when_flag_off(self):
        """When not in offline mode and flag is OFF, dispatch is prevented."""
        with patch.dict(os.environ, {"WEEKLY_BRIEF_ENABLED": "0"}):
            result = generate_weekly_brief(
                bundle_source=DEFAULT_SAMPLE_BUNDLE,
                options={"offline_mode": False},
                enforce_feature_flag=True,
            )
            self.assertEqual(result["status"], "disabled_by_feature_flag")
            self.assertFalse(result["feature_flag_active"])

    def test_offline_prototype_generation_success(self):
        """In offline prototype mode, generator produces complete HTML and Plain Text."""
        result = generate_weekly_brief(
            bundle_source=DEFAULT_SAMPLE_BUNDLE,
            member={"name": "Rajesh Kumar", "email": "rajesh@example.com", "token": "test_tok_99"},
            options={"offline_mode": True, "date_range_str": "26 Oct – 01 Nov 2026"},
        )
        self.assertEqual(result["status"], "generated")
        self.assertTrue(result["offline_prototype"])
        self.assertIn("Weekly Member IPO Brief", result["subject"])
        self.assertIn("26 Oct – 01 Nov 2026", result["subject"])

        # Check HTML and plain text
        html = result["html"]
        text = result["plain_text"]
        self.assertIn("Rajesh Kumar", html)
        self.assertIn("Rajesh Kumar", text)
        self.assertIn("Aura Semiconductor Limited", html)
        self.assertIn("Aura Semiconductor Limited", text)

    def test_mandatory_statutory_labels_in_outputs(self):
        """Allotment must be labelled 'estimate' and GMP labelled 'unofficial'."""
        result = generate_weekly_brief(bundle_source=DEFAULT_SAMPLE_BUNDLE)
        html = result["html"].lower()
        text = result["plain_text"].lower()

        # Allotment estimate label check
        self.assertIn("estimate", html)
        self.assertIn("estimate", text)
        self.assertIn("statistical estimate", html)
        self.assertIn("statistical estimate", text)

        # GMP unofficial label check
        self.assertIn("unofficial", html)
        self.assertIn("unofficial", text)
        self.assertIn("grey market premium", html)
        self.assertIn("grey market premium", text)

    def test_non_advisory_disclaimer_present(self):
        """Zero investment advice disclaimer and SEBI non-registration disclosure must be present."""
        result = generate_weekly_brief(bundle_source=DEFAULT_SAMPLE_BUNDLE)
        html = result["html"]
        text = result["plain_text"]

        self.assertIn("registered with SEBI as an Investment Adviser", html)
        self.assertIn("registered with SEBI as an Investment Adviser", text)
        self.assertIn("strictly for informational and educational purposes", html)
        self.assertIn("strictly for informational and educational purposes", text)

    def test_one_click_unsubscribe_and_dpdp_consent(self):
        """1-click unsubscribe and DPDP 2023 consent footer must exist in HTML and text."""
        member = {"name": "Pooja Sharma", "email": "pooja@domain.in", "token": "dpdp_secure_token_55"}
        result = generate_weekly_brief(bundle_source=DEFAULT_SAMPLE_BUNDLE, member=member)
        html = result["html"]
        text = result["plain_text"]

        # 1-click Unsubscribe
        self.assertIn("1-Click Unsubscribe", html)
        self.assertIn("1-click unsubscribe", text.lower())
        self.assertIn("email=pooja@domain.in", html)
        self.assertIn("token=dpdp_secure_token_55", html)

        # DPDP compliance
        self.assertIn("Digital Personal Data Protection", html)
        self.assertIn("DPDP", html)
        self.assertIn("Digital Personal Data Protection", text)
        self.assertIn("grievance@ipobulletin.com", html)
        self.assertIn("grievance@ipobulletin.com", text)

    def test_graceful_handling_of_empty_bundle(self):
        """Empty bundle data must render clean fallback text rather than failing or crashing."""
        empty_bundle = {"upcoming": [], "gmp": [], "subscription_snapshot": []}
        result = generate_weekly_brief(bundle_source=empty_bundle)
        self.assertEqual(result["status"], "generated")
        self.assertEqual(result["data_summary"]["open_issues_count"], 0)
        self.assertEqual(result["data_summary"]["upcoming_issues_count"], 0)
        self.assertEqual(result["data_summary"]["gmp_items_count"], 0)

        # Ensure falls back gracefully
        self.assertIn("No mainboard or SME issues are currently in active bidding", result["html"])
        self.assertIn("No active issues currently in bidding", result["plain_text"])


if __name__ == "__main__":
    unittest.main()
