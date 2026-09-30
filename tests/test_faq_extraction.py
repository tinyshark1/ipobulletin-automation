"""Unit test for F2 FAQ extraction and schema rebuilding."""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from seo.ai_schema_builder import extract_faqs_from_html
from quality.prepublish_gate import auto_fix

def test_faq_extraction_h2_section_with_three_h3():
    """
    Claude Review #2 F2 unit test:
    An HTML input with an <h2> section, then 3 FAQ <h3> questions,
    must give 3 clean single-line questions that match the visible text.
    """
    html_input = """
    <h2>Frequently Asked Questions</h2>
    
    <h3>Should investors apply for Apex Solar SME IPO shares based on valuations?</h3>
    <p>Investors should review the audited financial statements, working capital requirements, and order book visibility in the offer document before applying.</p>
    
    <h3>What is the Grey Market Premium (GMP) and listing expectation for Apex Solar?</h3>
    <p>Grey market premium quotes reflect informal sentiment across tracking platforms like Chittorgarh and IPOWatch and should be evaluated alongside fundamental multiples.</p>
    
    <h3>What are the primary operational risks highlighted for Apex Solar?</h3>
    <p>Key risk factors include raw material price fluctuations, customer concentration, and ongoing regulatory compliance in the renewable equipment segment.</p>
    """
    
    # 1. auto_fix rewrites any advice-oriented FAQ headings
    fixed_html, fixes = auto_fix(html_input)
    assert any("FAQ question" in f for f in fixes)
    
    # 2. extract_faqs_from_html extracts FAQs from rewritten HTML
    faqs = extract_faqs_from_html(fixed_html)
    assert len(faqs) == 3
    
    # 3. Must be clean single-line questions matching the visible text
    expected_q1 = "What should investors check before applying for Apex Solar SME IPO shares based on valuations?"
    expected_q2 = "What is the Grey Market Premium (GMP) and listing expectation for Apex Solar?"
    expected_q3 = "What are the primary operational risks highlighted for Apex Solar?"
    
    assert faqs[0]["question"] == expected_q1
    assert faqs[1]["question"] == expected_q2
    assert faqs[2]["question"] == expected_q3
    
    for faq in faqs:
        assert "\n" not in faq["question"]
        assert len(faq["question"].strip()) > 10
        assert len(faq["answer"].strip()) > 20
