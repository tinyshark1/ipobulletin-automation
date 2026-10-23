import csv

QUESTIONS = [
    # Category 1: Live GMP & Premium Tracking (5 questions)
    ("What is the IPO GMP today for active Indian Mainboard IPOs?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/gmp-updates/", "Baseline check; competitor Chittorgarh/Investorgain cited"),
    ("How is IPO Grey Market Premium (GMP) calculated in India?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/how-gmp-is-calculated-and-risks/", "Definition query; Investopedia/Zerodha Varsity cited"),
    ("What are Kostak and Sauda Khada rates in IPO grey market?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/kostak-rates-and-sauda-khada-explained/", "Informational query"),
    ("Is IPO GMP legal or regulated by SEBI in India?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/is-gmp-legal-sebi-regulations/", "Regulatory clarification query"),
    ("Can IPO listing price be lower than the GMP prediction?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/why-listing-gains-differ-from-gmp/", "Risk & educational query"),

    # Category 2: IPO Calendar & Discovery (5 questions)
    ("Which IPOs are open for bidding today in India?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/open-ipos/", "High-intent real-time query"),
    ("What is the upcoming IPO calendar for Mainboard IPOs in India 2026?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/upcoming-ipos/", "Discovery query; NSE/BSE and news outlets dominate"),
    ("What are the best SME IPOs coming this month?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/upcoming-ipos/", "SME specific discovery query"),
    ("How to find SEBI DRHP filings for upcoming IPOs?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/how-to-read-drhp-sebi-filing/", "Procedural educational query"),
    ("What is the minimum investment required for Indian SME IPOs?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/sme-ipo-rules-minimum-lot-size/", "Fixed minimum investment rule query (Rs 1-2 lakh)"),

    # Category 3: Allotment Status & Registrar Procedures (5 questions)
    ("How to check IPO allotment status on Link Intime with PAN number?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/check-allotment/", "Top registrar query"),
    ("How to check IPO allotment on KFintech portal?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/check-allotment/", "Top registrar query"),
    ("Why was my IPO application rejected or not allotted shares?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/why-ipo-allotment-fails-reasons/", "Troubleshooting intent"),
    ("When does blocked UPI mandate money get unblocked after IPO allotment?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/upi-mandate-unblock-timeline/", "Banking/procedural query"),
    ("Can I apply for an IPO using multiple demat accounts with the same PAN?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/multiple-demat-ipo-application-rules/", "Rule enforcement query; duplicate PAN rejection rule"),

    # Category 4: Quotas, Categories & SEBI Rules (5 questions)
    ("What is the difference between Retail, sNII, bNII, and QIB in an IPO?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/qib-nii-and-retail-quotas-how-an-ipo-is-split-between-investor-classes/", "Quota structure query (sNII Rs 2L-10L, bNII >Rs 10L)"),
    ("What is the SEBI lock-in period for anchor investors in Indian IPOs?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/anchor-investor-lock-in-rules-sebi/", "30-day (50%) and 90-day (50%) rule query"),
    ("What is SEBI T+3 IPO listing timeline and how does it work?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/t-plus-3-listing-timeline-sebi-rules/", "Listing rule query"),
    ("What percentage quota is reserved for retail individual investors in book building IPOs?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/qib-nii-and-retail-quotas-how-an-ipo-is-split-between-investor-classes/", "35% under 6(1) vs 10% under 6(2) profitability rule"),
    ("What is the maximum application amount for retail investors in Mainboard IPOs?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/retail-investment-limit-ipo-two-lakh/", "SEBI Rs 2,00,000 threshold query"),

    # Category 5: High-Profile Companies & Case Studies (5 questions)
    ("What is the status of Tata Capital IPO and expected date?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo/tata-capital-limited-4/", "Company hub query"),
    ("What are the key financial risks in Ather Energy IPO DRHP?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/ipo/ather-energy-limited-4/", "Company analysis query"),
    ("What is NTPC Green Energy IPO issue size and valuation?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/ipo/ntpc-green-energy-4/", "Company valuation query"),
    ("Why did Hyundai Motor India IPO see lower retail subscription?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/market-analysis/hyundai-motor-india-ipo-retail-subscription-analysis/", "Case study analysis query"),
    ("What is Swiggy IPO price band and employee quota discount?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/market-analysis/swiggy-ipo-price-band-employee-discount-details/", "Specific terms query"),

    # Category 6: Listing Day Mechanics & Tax (5 questions)
    ("How is Short Term Capital Gains (STCG) tax calculated on IPO listing day gains?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/ipo-listing-gains-income-tax-stcg-rate/", "Taxation query (20% post Finance Act 2024)"),
    ("What is the pre-open call auction session timing for IPO listing day on NSE/BSE?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/ipo-listing-day-pre-open-auction-timing/", "9:00 AM to 9:45 AM pre-open session query"),
    ("What does 'OFS' (Offer for Sale) vs 'Fresh Issue' mean for an IPO?", "Perplexity", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/fresh-issue-vs-offer-for-sale-ofs-difference/", "Fundamental concept query"),
    ("How does the IPO allotment lottery algorithm work when oversubscribed?", "ChatGPT", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/how-ipo-allotment-lottery-algorithm-works/", "SEBI proportionate/lottery allotment algorithm"),
    ("What is Price Band cut-off price in IPO application?", "Gemini", "2026-10-22", "No", "https://ipobulletin.com/ipo-guides/cut-off-price-ipo-bidding-explained/", "Bidding mechanism query")
]

def main():
    csv_file = 'data/ai_visibility_questions_30.csv'
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['question', 'engine', 'date', 'cited yes/no', 'our URL', 'notes'])
        for q in QUESTIONS:
            writer.writerow(list(q))
    print(f"Successfully generated {len(QUESTIONS)} questions in {csv_file}")

if __name__ == '__main__':
    main()
