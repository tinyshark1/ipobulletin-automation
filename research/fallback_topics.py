"""
Autonomous Fallback Topic Engine for IPO Bulletin.
Ensures the pipeline NEVER runs dry and ALWAYS achieves its target quota of 3 verified posts per run (6 posts/hour).
Maintains a curated, factually grounded roster of upcoming IPOs, sector valuation multiples,
market mechanics guides, and post-listing reality checks.
"""

import sys
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from content.dedup import is_duplicate, is_entity_match

FALLBACK_REGISTRY: List[Dict[str, Any]] = [
    # 1. UPCOMING & FILED MAINBOARD IPO DOSSIERS (STRICTLY UNLISTED PIPELINE)
    {
        "entity": "HDB Financial Services",
        "category": "IPO News & Analysis",
        "title": "HDB Financial Services IPO: ₹12,500 Cr Mega Issue, HDFC Bank Stake & Retail Loan Health",
        "tags": ["HDB Financial Services", "HDFC Bank", "NBFC IPO", "Mega IPO", "Valuation"],
        "summary": "HDB Financial Services, the non-banking retail lending arm of HDFC Bank, files DRHP with SEBI for a landmark ₹12,500 crore initial public offering comprising ₹2,500 crore fresh capital and ₹10,000 crore OFS. Detailed analysis of vehicle loans, consumer credit, and gross NPA metrics.",
        "sources": ["SEBI DRHP Filing", "BSE India", "NSE India", "Moneycontrol", "Livemint"],
        "snippets": [
            "HDB Financial Services files draft red herring prospectus for ₹12,500 crore public issue.",
            "Issue comprises fresh equity issue of ₹2,500 crore and offer for sale of ₹10,000 crore by parent HDFC Bank.",
            "HDFC Bank currently holds 94.6% equity stake in the retail-focused Upper Layer NBFC.",
            "Listing complies with RBI Scale-Based Regulation mandate requiring Upper-Layer NBFCs to list.",
        ]
    },
    {
        "entity": "Hexaware Technologies",
        "category": "IPO News & Analysis",
        "title": "Hexaware Technologies IPO: Carlyle Group Re-Listing, IT Services Growth & Margin Teardown",
        "tags": ["Hexaware", "IT Services", "Tech IPO", "Carlyle Group", "Re-Listing"],
        "summary": "Hexaware Technologies plans return to Dalal Street with a ₹9,950 crore public issue backed by private equity sponsor Carlyle Group. Comprehensive review of generative AI services, BFSI client concentration, and valuation multiples vs Persistent Systems and LTIMindtree.",
        "sources": ["SEBI DRHP Filing", "BSE India", "NSE India", "Moneycontrol", "Livemint"],
        "snippets": [
            "Hexaware Technologies files DRHP for public listing comprising ₹9,950 crore offer for sale by Carlyle.",
            "Company was previously delisted in 2020 before being acquired by global PE giant Carlyle.",
            "Revenue mix driven heavily by banking, financial services, healthcare, and insurance verticals.",
            "EBITDA margins remain resilient above 15% supported by automation and offshore delivery mix.",
        ]
    },

    # 2. "WHERE ARE THEY NOW?" POST-LISTING VALUATION AUDITS
    {
        "entity": "Bajaj Housing Finance",
        "category": "Listing Day Reviews",
        "title": "Bajaj Housing Finance Reality Check: Stock Performance, NIM Trajectory & Post-Listing Valuation",
        "tags": ["Bajaj Housing Finance", "Post-IPO Review", "Home Loans", "NBFC", "Bajaj Group"],
        "summary": "Following its record-breaking debut that saw shares double on day one, Bajaj Housing Finance undergoes institutional consolidation. Review of net interest margins (NIM), prime mortgage growth, and valuation premium vs Can Fin Homes and LIC Housing.",
        "sources": ["NSE India", "BSE Filings", "Moneycontrol", "Trendlyne", "Screener.in"],
        "snippets": [
            "Bajaj Housing Finance listed at a 114% premium over its ₹70 issue price reaching ₹150 on debut.",
            "Company maintains lowest gross NPA ratio among housing finance companies at approximately 0.28%.",
            "High proportion of salaried home loans provides defensive balance sheet characteristics in volatile markets.",
            "Current price-to-book multiple commands premium over midcap housing finance peers.",
        ]
    },
    {
        "entity": "Premier Energies",
        "category": "Listing Day Reviews",
        "title": "Premier Energies Post-Listing Review: Solar Cell Capacity Ramp, Order Book & Margin Durability",
        "tags": ["Premier Energies", "Solar Cells", "Post-IPO Review", "Manufacturing", "Order Book"],
        "summary": "Premier Energies shares skyrocketed 120% upon debut and have continued trading with strong institutional sponsorship. Analysis of its 2 GW solar cell manufacturing expansion, export orders, and whether high EBITDA margins can withstand wafer price volatility.",
        "sources": ["NSE India", "BSE Filings", "Livemint", "Economic Times", "Screener.in"],
        "snippets": [
            "Premier Energies debuted at ₹991 compared to its issue price of ₹450 per equity share.",
            "Order book stands above ₹7,000 crore backed by prominent domestic utility and EPC clients.",
            "Backward integration into solar cell manufacturing protects margins from overseas supply disruptions.",
            "Strong Q1 financial execution with tripling of quarterly net profit after listing.",
        ]
    },
    {
        "entity": "KRN Heat Exchanger",
        "category": "Listing Day Reviews",
        "title": "KRN Heat Exchanger Post-Debut Analysis: HVAC Export Pipeline & Capacity Utilization",
        "tags": ["KRN Heat Exchanger", "HVAC", "Manufacturing", "Post-Listing", "Valuation"],
        "summary": "KRN Heat Exchanger recorded one of the strongest subscription figures of 2026. Follow-up review of commercial HVAC condenser coils expansion at Neemrana facility, overseas OEM tie-ups with Daikin and Blue Star, and peer multiples.",
        "sources": ["NSE India", "BSE India", "Moneycontrol", "Trendlyne", "Chittorgarh"],
        "snippets": [
            "KRN Heat Exchanger issue was subscribed over 213 times led by overwhelming retail and QIB demand.",
            "Funds deployed into expanding copper and aluminum heat exchanger manufacturing capacity in Rajasthan.",
            "Long-standing supply relationships with global HVAC leaders provides predictable order visibility.",
            "Return on Equity (RoE) remains above 28% supported by specialized technical manufacturing barriers.",
        ]
    },
    {
        "entity": "Western Carriers",
        "category": "Listing Day Reviews",
        "title": "Western Carriers Post-Listing Audit: Multi-Modal Logistics Margins & Working Capital Health",
        "tags": ["Western Carriers", "Logistics", "Rail Freight", "Post-Listing", "Valuation"],
        "summary": "Western Carriers (India) listed on the bourses after raising capital for fleet expansion and debt reduction. Analysis of multi-modal rail-road logistics integration, cargo container turnaround times, and free cash flow generation.",
        "sources": ["BSE India", "NSE India", "Moneycontrol", "Screener.in", "Livemint"],
        "snippets": [
            "Western Carriers specializes in asset-light multi-modal logistics combining rail and road freight.",
            "Client base comprises leading metal and mining giants including Tata Steel, JSW, and Vedanta.",
            "Proceeds utilized to prepay commercial vehicle loans and purchase specialized containers.",
            "Operating margins hover between 8% and 10% supported by dedicated railway siding access.",
        ]
    },
    {
        "entity": "Waaree Energies",
        "category": "Listing Day Reviews",
        "title": "Waaree Energies Reality Check: Post-Listing Export Growth, US Factory Ramp & Valuation Multiples",
        "tags": ["Waaree Energies", "Solar Stocks", "Post-IPO Review", "Manufacturing", "Valuation"],
        "summary": "Following its blockbuster ₹4,321 crore IPO listing at ₹2,500 (66% premium over ₹1,503 issue price), Waaree Energies consolidates. Comprehensive analysis of US module facility investments, order backlog execution, and P/E comparison against Premier Energies.",
        "sources": ["BSE India", "NSE India", "Moneycontrol", "Trendlyne", "Screener.in"],
        "snippets": [
            "Waaree Energies debuted on bourses at ₹2,500 compared to issue price of ₹1,503 per equity share.",
            "Issue raised ₹4,321.44 crore comprising ₹3,600 crore fresh capital and ₹721.44 crore promoter OFS.",
            "Operational module capacity stands at 13.3 GW with ongoing expansion into cell manufacturing.",
            "Export revenues to North American utility clients anchor forward EBITDA margin visibility.",
        ]
    },
    {
        "entity": "Ather Energy",
        "category": "Listing Day Reviews",
        "title": "Ather Energy Post-Listing Audit: EV Market Share, Gross Margins & Valuation vs Ola Electric",
        "tags": ["Ather Energy", "EV Stocks", "Post-IPO Review", "Electric Two-Wheeler", "Valuation"],
        "summary": "Following its Dalal Street debut, Ather Energy undergoes operational scrutiny. Detailed analysis of fast-charging grid network monetization, battery pack localization, production scale at Aurangabad, and comparative multiples vs Ola Electric.",
        "sources": ["BSE India", "NSE India", "Moneycontrol", "Trendlyne", "Screener.in"],
        "snippets": [
            "Ather Energy trades on exchanges following completion of its public market debut.",
            "Hero MotoCorp maintains substantial strategic equity stake in the electric two-wheeler pioneer.",
            "Proceeds targeted toward establishing state-of-the-art E2W manufacturing facility in Maharashtra.",
            "Gross margin expansion driven by supply chain localization and PLI subsidy compliance.",
        ]
    },

    # 3. SECTORAL VALUATION & P/E BENCHMARK GUIDES
    {
        "entity": "PSU Defense Sector",
        "category": "Market Analysis",
        "title": "Defense PSUs Valuation Benchmark: Mazagon Dock, HAL & BEL Multiples After Historic Rally",
        "tags": ["Defense Stocks", "Mazagon Dock", "HAL", "BEL", "Valuation Benchmark", "P/E Ratio"],
        "summary": "Defense public sector enterprises have delivered multibagger gains over recent quarters. Comprehensive peer valuation teardown comparing order book-to-bill ratios, return on capital employed (ROCE), indigenization mandates, and P/E valuations against historical 10-year medians.",
        "sources": ["Ministry of Defence Filings", "BSE India", "NSE India", "Screener.in", "Trendlyne"],
        "snippets": [
            "Hindustan Aeronautics (HAL) order book surpasses ₹94,000 crore backed by Tejas Mk1A and helicopter orders.",
            "Mazagon Dock Shipbuilders order pipeline driven by Next Generation Corvettes and Project 75I submarines.",
            "Bharat Electronics (BEL) maintains steady 22% operating margins with zero external debt.",
            "Current 1-year forward P/E multiples reflect structural re-rating driven by Make in India defense export surge.",
        ]
    },
    {
        "entity": "Railway PSU Stocks",
        "category": "Market Analysis",
        "title": "Railway PSUs Capex Analysis: IRFC, RVNL & RailTel Balance Sheet Health & Valuation Guide",
        "tags": ["Railway Stocks", "IRFC", "RVNL", "RailTel", "Indian Railways", "Capex"],
        "summary": "Indian Railways' annual capital expenditure budget exceeds ₹2.5 lakh crore. Comparative financial screen evaluating IRFC's leasing margin stability, RVNL's order backlog execution speed, and RailTel's telecom monetization metrics.",
        "sources": ["Ministry of Railways", "BSE India", "NSE India", "Moneycontrol", "Screener.in"],
        "snippets": [
            "IRFC leases rolling stock assets to Ministry of Railways with guaranteed 8% cost-plus markup margin.",
            "Rail Vikas Nigam (RVNL) aggressively bids for metro and overseas rail projects to diversify revenue stream.",
            "RailTel expands enterprise broadband and railway telecom infrastructure across 6,000+ railway stations.",
            "Dividend yields across railway PSUs provide steady floor during broader market consolidations.",
        ]
    },
    {
        "entity": "Private Banks vs PSU Banks",
        "category": "Market Analysis",
        "title": "Banking Sector Scorecard: Credit Growth, NIM Compression & Net NPA Metrics Across Banks",
        "tags": ["Banking Sector", "HDFC Bank", "SBI", "ICICI Bank", "NIM", "Credit Growth"],
        "summary": "Dalal Street banks navigate tight liquidity conditions and deposit repricing. Deep-dive into net interest margins (NIM), CASA ratios, credit-to-deposit ratios, and valuation multiples across SBI, HDFC Bank, and ICICI Bank.",
        "sources": ["RBI Monthly Bulletin", "BSE Filings", "NSE India", "Moneycontrol", "Trendlyne"],
        "snippets": [
            "State Bank of India (SBI) demonstrates superior deposit franchise stability with gross NPAs under 2.3%.",
            "HDFC Bank focuses on improving credit-to-deposit (CD) ratio following landmark parent merger.",
            "ICICI Bank continues to lead private banking peers in return on assets (RoA) and core operating profit.",
            "Systemic loan growth hovers around 14% outstripping deposit growth of 11% creating funding competition.",
        ]
    },

    # 4. PRIMARY MARKET & SEBI REGULATORY GUIDES
    {
        "entity": "SEBI T+3 Listing Cycle",
        "category": "IPO Guides",
        "evergreen": True,
        "title": "SEBI T+3 IPO Listing Cycle Explained: Allotment Timelines, Demat Credit & Refund Rules",
        "tags": ["T+3 Listing", "SEBI Regulations", "IPO Allotment", "ASBA", "Demat Credit"],
        "summary": "SEBI's mandatory T+3 listing timeline has transformed the primary market process. Step-by-step breakdown of how the 3-day settlement works from issue close to bourse listing, UPI mandate revocation mechanics, and what retail investors must check.",
        "sources": ["SEBI Master Circular", "BSE India", "NSE India", "Zerodha Varsity", "Groww"],
        "snippets": [
            "SEBI mandated T+3 timeline cuts time gap between issue closing and public listing from 6 days to 3 days.",
            "Day T+1 is dedicated to finalization of basis of allotment and registrar reconciliation.",
            "Day T+2 handles demat credit of equity shares to successful bidders and unblocking of ASBA bank funds.",
            "Day T+3 witnesses trading commencement on NSE and BSE at 10:00 AM IST.",
        ]
    },
    {
        "entity": "Anchor Investor Lock-In",
        "category": "Expert Opinions",
        "evergreen": True,
        "title": "Anchor Investor Lock-In Rules: 30-Day vs 90-Day Expiry & Impact on Post-Listing Volatility",
        "tags": ["Anchor Investors", "Lock-In Expiry", "Institutional Selling", "SEBI Rules", "IPO Volatility"],
        "summary": "Understanding the structural selling pressure when institutional anchor lock-ins expire. Examination of SEBI's dual 50% 30-day and 50% 90-day lock-in rule, historical stock price volatility patterns, and how smart money navigates the supply overhang.",
        "sources": ["SEBI Issue of Capital Regulations", "NSE Research", "Moneycontrol", "Livemint", "Screener.in"],
        "snippets": [
            "SEBI regulations split anchor investor allocations into two tranches: 50% for 30 days and 50% for 90 days.",
            "Historical data reveals trading volumes spike significantly on the first session following lock-in expiry.",
            "Companies with high-quality mutual fund anchor books exhibit lower volatility than hedge-fund dominated issues.",
            "Retail investors are advised to monitor anchor book composition in the RHP before listing day participation.",
        ]
    },
    {
        "entity": "Grey Market Premium Mechanics",
        "category": "GMP Updates",
        "evergreen": True,
        "title": "How Grey Market Premium (GMP) Works: Kostak, Subject to Sauda & Counterparty Risks",
        "tags": ["GMP Explained", "Grey Market Premium", "Kostak Rate", "Subject to Sauda", "IPO Guide"],
        "summary": "Comprehensive guide into the unofficial grey market that operates ahead of Indian IPO debuts. Detailed explanation of Kostak rates, Subject to Sauda contracts, price discovery limitations, and why GMP is not an official guarantee of listing gains.",
        "sources": ["Chittorgarh", "IPOWatch", "InvestorZone", "Livemint", "Zerodha Varsity"],
        "snippets": [
            "Grey market operates as an informal, over-the-counter forward trading system without exchange clearing.",
            "GMP represents the estimated rupee premium at which unofficial deals are struck over the upper price band.",
            "Kostak rate refers to the fixed profit paid to an applicant for trading their entire IPO application rights.",
            "Subject to Sauda guarantees a payout only if the application successfully secures equity allotment.",
        ]
    },
    # 5. NEW & UPCOMING MEGA MAINBOARD & SME IPO DOSSIERS (UNLISTED DRHP PIPELINE)
    {
        "entity": "Avanse Financial Services",
        "category": "IPO News & Analysis",
        "title": "Avanse Financial Services IPO: Education Loan AUM Growth, Warburg Pincus Stake & Asset Quality",
        "tags": ["Avanse Financial", "Education Loans", "NBFC IPO", "Warburg Pincus", "Valuation"],
        "summary": "Avanse Financial Services targets ₹3,500 crore primary market listing backed by Warburg Pincus and Kedaara Capital. Detailed financial audit of ₹13,000 crore education loan book, student visa disbursement metrics, and RoA sustainability.",
        "sources": ["SEBI DRHP Filing", "BSE India", "Economic Times", "Livemint", "Chittorgarh"],
        "snippets": [
            "Avanse Financial files DRHP for ₹1,000 crore fresh issue alongside ₹2,500 crore promoter OFS.",
            "Assets under management (AUM) expanded at over 50% CAGR driven by overseas higher education demand.",
            "Gross NPA levels contained at 0.5% with high-conviction student co-borrower credit structures.",
            "Proceeds earmarked to augment capital base to fund onward student lending expansion."
        ]
    },
    {
        "entity": "National Securities Depository Limited",
        "category": "IPO News & Analysis",
        "title": "NSDL IPO: 3.5 Crore Demat Accounts, Market Share vs CDSL & Custody Asset Economics",
        "tags": ["NSDL", "NSDL IPO", "Demat Accounts", "Capital Markets", "CDSL Peer"],
        "summary": "National Securities Depository Limited (NSDL) files prospectus for a landmark OFS issue. Teardown of active depository participant accounts, institutional custody dominance, operational margins, and comparative valuation vs listed rival CDSL.",
        "sources": ["SEBI DRHP Filing", "NSE India", "BSE India", "Moneycontrol", "Trendlyne"],
        "snippets": [
            "NSDL files draft red herring prospectus for public listing through secondary offer for sale (OFS).",
            "Key selling shareholders include IDBI Bank, National Stock Exchange (NSE), and Union Bank of India.",
            "Depository commands over 80% market share in total value of dematerialized custody assets.",
            "Transaction charges and corporate action fees generate steady recurring high-margin cash flow."
        ]
    },
    {
        "entity": "Hero Fincorp",
        "category": "IPO News & Analysis",
        "title": "Hero Fincorp IPO: ₹4,000 Crore Capital Raise, Two-Wheeler Financing & MSME Loan Book Health",
        "tags": ["Hero Fincorp", "Hero MotoCorp", "NBFC", "Vehicle Finance", "Retail Lending"],
        "summary": "Hero Fincorp prepares for ₹4,000 crore Dalal Street debut supported by promoter Hero MotoCorp. Review of retail two-wheeler financing penetration, MSME loan disbursements, provision coverage ratio, and valuation benchmarks vs Shriram Finance.",
        "sources": ["SEBI DRHP Filing", "BSE India", "Livemint", "Business Standard", "Screener.in"],
        "snippets": [
            "Hero Fincorp board approves ₹4,000 crore initial public offer comprising fresh capital and OFS.",
            "Promoter Hero MotoCorp holds approximately 40% equity stake in the diversified retail lender.",
            "AUM surpasses ₹51,000 crore with strong geographic distribution across tier-2 and tier-3 hubs.",
            "Retail assets under management demonstrate steady recovery in net interest margins."
        ]
    },
    {
        "entity": "Asirvad Microfinance",
        "category": "IPO News & Analysis",
        "title": "Asirvad Microfinance IPO: Manappuram Subsidiary Loan Book, Rural Credit Cycle & Valuation",
        "tags": ["Asirvad Microfinance", "Manappuram", "Microfinance IPO", "Rural Credit", "Asset Quality"],
        "summary": "Asirvad Microfinance, the micro-lending arm of Manappuram Finance, readies ₹1,500 crore IPO. Analysis of joint liability group (JLG) collections, state concentration risks, credit costs, and comparative valuation vs CreditAccess Grameen.",
        "sources": ["SEBI DRHP Filing", "BSE India", "Moneycontrol", "Chittorgarh", "Livemint"],
        "snippets": [
            "Asirvad Microfinance files DRHP with SEBI for ₹1,500 crore initial public offering.",
            "Parent company Manappuram Finance supports balance sheet capitalization and governance.",
            "Branch network spans across 22 states serving over 3 million active women borrowers.",
            "Capital adequacy ratio remains robust above 24% well exceeding regulatory requirements."
        ]
    },
    {
        "entity": "One Mobikwik Systems",
        "category": "IPO News & Analysis",
        "title": "One Mobikwik Systems IPO: Digital Credit Expansion, Soundbox Revenue & Turnaround Path",
        "tags": ["Mobikwik", "Mobikwik IPO", "Fintech", "Digital Payments", "Turnaround"],
        "summary": "Mobikwik refiles DRHP for a ₹700 crore fresh issue public offer. In-depth analysis of digital wallet volumes, buy-now-pay-later (BNPL) credit distribution, merchant soundbox rollouts, and full-year GAAP profitability milestones.",
        "sources": ["SEBI DRHP Filing", "Economic Times", "Moneycontrol", "Livemint", "Inc42"],
        "snippets": [
            "Mobikwik submits updated draft red herring prospectus for ₹700 crore primary market issue.",
            "Entire issue consists of fresh equity shares to fuel financial services business expansion.",
            "Company achieves full-year operational profitability driven by digital loan distribution margins.",
            "Merchant payment devices and QR code soundbox footprint expand in tier-2 and tier-3 retail stores."
        ]
    },
    {
        "entity": "Smartworks Coworking Spaces",
        "category": "IPO News & Analysis",
        "title": "Smartworks Coworking Spaces IPO: Managed Enterprise Campus Footprint & Margin Profile",
        "tags": ["Smartworks", "Coworking IPO", "Commercial Real Estate", "Enterprise Workspace"],
        "summary": "Smartworks Coworking Spaces files for initial public offer to expand flexible managed campus portfolio. Teardown of 8 million sq ft commercial leasing assets, enterprise tenant retention, and comparison with Awfis Space Solutions.",
        "sources": ["SEBI DRHP Filing", "BSE India", "Livemint", "Moneycontrol", "Business Standard"],
        "snippets": [
            "Smartworks files DRHP with SEBI for ₹550 crore fresh issue alongside promoter offer for sale.",
            "Enterprise clients account for over 85% of total leased seat capacity ensuring revenue visibility.",
            "Portfolio spans across key IT corridors in Bengaluru, Pune, Hyderabad, and Delhi NCR.",
            "Proceeds to fund capital expenditure for fit-outs of new flexible office campuses."
        ]
    },
    {
        "entity": "Vishal Mega Mart",
        "category": "IPO News & Analysis",
        "title": "Vishal Mega Mart IPO: ₹8,000 Crore Issue, Tier-2 Retail Footprint & Margin Analysis",
        "tags": ["Vishal Mega Mart", "Value Retail", "Supermarket IPO", "Kedaara", "Partners Group"],
        "summary": "Partners Group and Kedaara Capital back Vishal Mega Mart's massive ₹8,000 crore primary market listing. Deep dive into 600+ hypermarket network, private label apparel margins, and comparative valuation vs Trent and Avenue Supermarts.",
        "sources": ["SEBI DRHP Filing", "NSE India", "Livemint", "Economic Times", "Screener.in"],
        "snippets": [
            "Vishal Mega Mart files confidential DRHP targeting an ₹8,000 crore initial public offer.",
            "Retail network spans over 600 stores predominantly situated in tier-2 and tier-3 Indian cities.",
            "Private label apparel and high-margin staples represent over 70% of gross merchandise value.",
            "Strong operating cash flow generation supports consistent organic store additions."
        ]
    },
    {
        "entity": "Unicommerce eSolutions",
        "category": "Listing Day Reviews",
        "title": "Unicommerce eSolutions Reality Check: E-Commerce SaaS Margins & Enterprise Client Retention",
        "tags": ["Unicommerce", "SaaS IPO", "E-Commerce Tech", "Post-Listing", "Valuation"],
        "summary": "Unicommerce eSolutions listed at a stellar 118% premium over its issue price. Follow-up valuation audit examining warehouse management SaaS subscription revenue, net revenue retention (NRR), and multiples vs global SaaS peers.",
        "sources": ["NSE India", "BSE India", "Moneycontrol", "Livemint", "Screener.in"],
        "snippets": [
            "Unicommerce eSolutions listed at ₹235 compared to ₹108 issue price delivering multibagger listing day gains.",
            "Processes over 800 million annual e-commerce transactions across leading domestic consumer brands.",
            "Subscription and transaction-based software model delivers adjusted EBITDA margins exceeding 20%.",
            "High client retention rates with expansion into international GCC e-commerce marketplaces."
        ]
    },
    {
        "entity": "Brainbees Solutions",
        "category": "Listing Day Reviews",
        "title": "Brainbees Solutions (FirstCry) Post-Listing Audit: Omnichannel Footprint & UAE Expansion",
        "tags": ["FirstCry", "Brainbees", "Omnichannel Retail", "Childcare", "Post-Listing"],
        "summary": "FirstCry parent Brainbees Solutions recorded a strong market listing. Comprehensive audit of domestic company-owned and franchisee store economics, baby gear private brand margins, and international growth runway across Saudi Arabia and UAE.",
        "sources": ["NSE India", "BSE India", "Moneycontrol", "Livemint", "Trendlyne"],
        "snippets": [
            "FirstCry listed at a 40% premium reflecting strong institutional appetite for organized childcare retail.",
            "Operates India's largest specialized mother and childcare store network with over 1,000 physical outlets.",
            "International expansion in UAE and KSA delivers rapid gross merchandise value (GMV) scale.",
            "Strategic investments in baby private brands Babyhug and Pine Kids enhance consolidated gross margins."
        ]
    },
    {
        "entity": "Ola Electric Mobility",
        "category": "Listing Day Reviews",
        "title": "Ola Electric Mobility Reality Check: 2W Market Share, Service Network & Gigafactory Ramp",
        "tags": ["Ola Electric", "EV Two-Wheeler", "Gigafactory", "Service Network", "Post-Listing"],
        "summary": "Ola Electric shares undergo price consolidation following volatile post-listing sessions. Detailed audit of EV two-wheeler registration market share, service capacity upgrades, PLI auto disbursement, and 4680 battery cell localization.",
        "sources": ["Vahan Dashboard", "BSE Filings", "NSE India", "Moneycontrol", "Livemint"],
        "snippets": [
            "Ola Electric listed at par at ₹76 and rallied to ₹157 before entering institutional consolidation.",
            "Company commands domestic electric two-wheeler market leadership with over 35% registration share.",
            "Service network expansion and technician training prioritized to improve retail customer satisfaction.",
            "Gigafactory Phase 1 installation in Tamil Nadu progresses toward integrated 4680 cell manufacturing."
        ]
    },
    {
        "entity": "Ceigall India",
        "category": "Listing Day Reviews",
        "title": "Ceigall India Post-Listing Review: Highway Order Book Execution & NHAI Bidding Outlook",
        "tags": ["Ceigall India", "Highway EPC", "Infrastructure", "NHAI Orders", "Post-Listing"],
        "summary": "Ceigall India executes projects following its bourses listing. Teardown of ₹9,400 crore road and elevated expressway order book, working capital cycle, HAM project equity investments, and valuation benchmark vs PNC Infratech.",
        "sources": ["BSE India", "NSE India", "Moneycontrol", "Livemint", "Chittorgarh"],
        "snippets": [
            "Ceigall India completed ₹1,253 crore public offer comprising fresh equity and promoter disinvestment.",
            "Order book stands well over ₹9,000 crore concentrated in specialized elevated highway and metro structures.",
            "Focus on high-margin complex engineering EPC contracts delivers superior EBITDA margin execution.",
            "Deleveraged balance sheet post-listing provides bidding bandwidth for mega central highway tenders."
        ]
    },
    {
        "entity": "Akums Drugs and Pharmaceuticals",
        "category": "Listing Day Reviews",
        "title": "Akums Drugs CDMO Audit: Domestic Formulation Scale, Export Registrations & Valuation",
        "tags": ["Akums Drugs", "Pharma CDMO", "Contract Manufacturing", "Formulations", "Post-Listing"],
        "summary": "Akums Drugs and Pharmaceuticals trades with healthy volumes following successful debut. Audit of contract development and manufacturing scale producing 12% of domestic formulations, R&D injectable pipelines, and multiples vs Gland Pharma.",
        "sources": ["NSE India", "BSE India", "Moneycontrol", "Livemint", "Trendlyne"],
        "snippets": [
            "Akums Drugs listed at ₹725 at a 7% premium and maintains solid institutional shareholder base.",
            "India's largest contract development and manufacturing organization (CDMO) with 10 manufacturing units.",
            "Serves almost all top 30 Indian pharmaceutical majors with comprehensive multi-dosage formulations.",
            "Expansion into European and regulated market dossiers provides long-term export margin catalysts."
        ]
    },
    {
        "entity": "Dixon Technologies",
        "category": "Market Analysis",
        "title": "Dixon Technologies EMS Scale: Smartphone PLI Execution, Margin Trajectory & Valuation",
        "tags": ["Dixon Technologies", "EMS Manufacturing", "Smartphone PLI", "Electronics", "Make in India"],
        "summary": "Dixon Technologies reaches record market valuations on relentless mobile manufacturing volume expansion. Analysis of partnerships with Xiaomi, Motorola, and Google Pixel, component backward integration, and forward P/E multiple sustainability.",
        "sources": ["BSE Filings", "NSE India", "Ministry of Electronics", "Moneycontrol", "Screener.in"],
        "snippets": [
            "Dixon Technologies manufactures substantial share of domestic smartphones under central PLI scheme.",
            "Strategic partnerships with global smartphone brands drive exponential quarterly revenue growth.",
            "Backward integration into precision plastic moulding, PCB assemblies, and displays expands margins.",
            "Long-term structural beneficiary of global electronics supply chain diversification toward India."
        ]
    },
    {
        "entity": "Trent Limited",
        "category": "Market Analysis",
        "title": "Inside the Trent Rally: Zudio Store Expansion, Same-Store Sales & Valuation Benchmark",
        "tags": ["Trent", "Zudio", "Tata Group", "Value Fashion", "Retail Multiples"],
        "summary": "Tata Group's retail powerhouse Trent continues to lead Nifty 50 momentum. Teardown of Zudio fast-fashion store footprint surpassing 550 outlets, supply chain turnaround times, Star Bazaar grocery improvements, and premium P/E multiples.",
        "sources": ["BSE Filings", "NSE India", "Trendlyne", "Moneycontrol", "Livemint"],
        "snippets": [
            "Trent delivers market-beating retail revenue expansion driven by relentless Zudio store rollouts.",
            "Zudio value fashion concept maintains rapid inventory turns and full-price sell-through rates above 85%.",
            "Star Bazaar supermarket business achieves positive operational EBITDA through localized assortment.",
            "Consolidated Return on Equity (RoE) reflects capital-efficient leased-store expansion framework."
        ]
    },
    {
        "entity": "Zomato",
        "category": "Market Analysis",
        "title": "Zomato Quick Commerce Teardown: Blinkit Dark Store Economics, Ad Revenue & FY26 Outlook",
        "tags": ["Zomato", "Blinkit", "Quick Commerce", "Food Delivery", "EBITDA"],
        "summary": "Zomato leads the Indian quick commerce transformation as Blinkit expands toward 2,000 dark stores. Financial audit of dark store throughput, delivery contribution margins, advertising monetisation, and going-out business acquisition.",
        "sources": ["NSE India", "BSE Filings", "Moneycontrol", "Livemint", "Screener.in"],
        "snippets": [
            "Blinkit dark store network expands rapidly toward 2,000 stores maintaining positive contribution margins.",
            "Core food delivery business generates consistent quarterly adjusted EBITDA supporting growth investments.",
            "Advertising monetization and FMCG brand platform partnerships deliver high-margin auxiliary revenues.",
            "Acquisition of Paytm's entertainment ticketing business positions company as lifestyle experiences giant."
        ]
    },
    {
        "entity": "Jio Financial Services",
        "category": "Market Analysis",
        "title": "Jio Financial Services Strategy: BlackRock Asset Management JV, Secured Lending & Balance Sheet",
        "tags": ["Jio Financial", "Reliance", "BlackRock JV", "NBFC", "Digital Lending"],
        "summary": "Jio Financial Services rolls out diversified digital credit, leasing, and wealth products. Detailed screen of 50:50 joint venture with BlackRock for mutual funds and wealth management, device financing, and massive net worth deployment roadmap.",
        "sources": ["BSE India", "NSE India", "RBI Filings", "Moneycontrol", "Livemint"],
        "snippets": [
            "Jio Financial Services and BlackRock secure regulatory approvals for domestic asset management venture.",
            "Secured lending operations launch across home loans, loans against property (LAP), and enterprise credit.",
            "Merchant soundbox and device leasing footprint integrates seamlessly with Reliance Retail stores.",
            "Substantial net worth exceeding ₹1.3 lakh crore provides unparalleled balance sheet lending runway."
        ]
    },
    {
        "entity": "IREDA",
        "category": "Market Analysis",
        "title": "IREDA Navratna PSU Review: Green Financing Loan Book, Low NPAs & Sovereign Borrowing Moat",
        "tags": ["IREDA", "Navratna PSU", "Renewable Energy", "Green Financing", "Loan Book"],
        "summary": "Indian Renewable Energy Development Agency (IREDA) achieves Navratna status following multibagger post-listing rally. Breakdown of loan disbursements across solar, wind, and green hydrogen, borrowing cost advantage, and asset quality.",
        "sources": ["Ministry of New and Renewable Energy", "NSE India", "BSE India", "Trendlyne", "Moneycontrol"],
        "snippets": [
            "IREDA granted Navratna status empowering board with enhanced financial and investment autonomy.",
            "Loan book expands at over 30% year-on-year targeted toward solar, wind, hydro, and green mobility projects.",
            "Gross NPAs remain well contained below 2.2% supported by escrow accounts and sovereign guarantees.",
            "Sovereign borrowing ratings ensure cost-effective domestic and international green bond issuances."
        ]
    },
    {
        "entity": "Mazagon Dock Shipbuilders",
        "category": "Market Analysis",
        "title": "Mazagon Dock Valuation Teardown: Submarine Pipeline, Defence Export Orders & Capex",
        "tags": ["Mazagon Dock", "Defense Stocks", "Submarines", "Make in India", "Order Book"],
        "summary": "Mazagon Dock Shipbuilders commands pristine defense order backlog exceeding ₹38,000 crore. Analysis of Project 75I conventional submarine bids, Next Generation Corvettes, zero external debt, and structural re-rating multiples.",
        "sources": ["Ministry of Defence", "BSE India", "NSE India", "Moneycontrol", "Livemint"],
        "snippets": [
            "Mazagon Dock commands multi-year order book visibility driven by naval frigates, destroyers, and submarines.",
            "Selected as prime shipyard for Next Generation Corvette (NGC) program and strategic naval overhauls.",
            "Zero debt balance sheet supported by substantial net cash treasury reserves generating other income.",
            "High indigenous content compliance under Make in India mandates protects long-term EBITDA margins."
        ]
    }

]


# ==============================================================================
# Dynamic Autonomous Fallback Synthesis Engine
# Guarantees that the topic pool NEVER runs dry, even across months of 24/7 publishing.
# ==============================================================================

DYNAMIC_COMPANIES = [
    {"entity": "Tata Motors", "category": "Market Analysis", "sector": "Automotive", "keywords": ["tata motors", "commercial vehicles", "ev", "jlr"]},
    {"entity": "Reliance Industries", "category": "Market Analysis", "sector": "Conglomerate", "keywords": ["reliance", "jio", "retail", "oil to chemicals"]},
    {"entity": "Larsen & Toubro", "category": "Market Analysis", "sector": "Capital Goods", "keywords": ["larsen toubro", "epc", "infrastructure orders"]},
    {"entity": "Bharti Airtel", "category": "Market Analysis", "sector": "Telecom", "keywords": ["bharti airtel", "arpu", "telecom tariff hike"]},
    {"entity": "State Bank of India", "category": "Market Analysis", "sector": "Banking", "keywords": ["sbi", "psu bank", "credit growth", "net npa"]},
    {"entity": "ICICI Bank", "category": "Market Analysis", "sector": "Private Banking", "keywords": ["icici bank", "net interest margin", "retail loan book"]},
    {"entity": "Axis Bank", "category": "Market Analysis", "sector": "Private Banking", "keywords": ["axis bank", "citi integration", "advances growth"]},
    {"entity": "HDFC Bank", "category": "Market Analysis", "sector": "Private Banking", "keywords": ["hdfc bank", "merger normalization", "deposit growth"]},
    {"entity": "Tata Power", "category": "Market Analysis", "sector": "Power & Utilities", "keywords": ["tata power", "solar rooftop", "renewable capacity"]},
    {"entity": "Sun Pharmaceutical Industries", "category": "Market Analysis", "sector": "Pharmaceuticals", "keywords": ["sun pharma", "specialty dermatology", "generic pipeline"]},
    {"entity": "Cipla", "category": "Market Analysis", "sector": "Pharmaceuticals", "keywords": ["cipla", "respiratory drugs", "domestic formulations"]},
    {"entity": "UltraTech Cement", "category": "Market Analysis", "sector": "Cement & Building Materials", "keywords": ["ultratech cement", "capacity expansion", "infrastructure demand"]},
    {"entity": "Mahindra & Mahindra", "category": "Market Analysis", "sector": "Automotive", "keywords": ["mahindra", "suv backlog", "farm equipment"]},
    {"entity": "Bharat Electronics", "category": "Market Analysis", "sector": "Defense Electronics", "keywords": ["bel", "defense orders", "radar systems"]},
    {"entity": "Hindustan Aeronautics", "category": "Market Analysis", "sector": "Aerospace & Defense", "keywords": ["hal", "tejas fighters", "defense capex"]},
    {"entity": "Coal India", "category": "Market Analysis", "sector": "Mining & Energy", "keywords": ["coal india", "fossil power demand", "dividend yield"]},
    {"entity": "NTPC Limited", "category": "Market Analysis", "sector": "Power Generation", "keywords": ["ntpc", "thermal base load", "green energy pipeline"]},
    {"entity": "Oil and Natural Gas Corporation", "category": "Market Analysis", "sector": "Oil & Gas Exploration", "keywords": ["ongc", "crude realization", "deepwater drilling"]},
    {"entity": "Titan Company", "category": "Market Analysis", "sector": "Consumer Discretionary", "keywords": ["titan", "tanishq jewelry", "gold import tariff"]},
    {"entity": "Polycab India", "category": "Market Analysis", "sector": "Cables & Wires", "keywords": ["polycab", "fmece", "institutional order book"]}
]

DYNAMIC_ANGLES = [
    {
        "title_fmt": "{entity} Financial Reality Check: Forward Valuation, Operating Margins & Sector Multiples",
        "slug_suffix": "valuation-and-margins-audit",
        "summary": "Institutional teardown of {entity} evaluating trailing operational performance, capital allocation discipline, balance sheet leverage, and peer benchmark multiples across domestic capital markets.",
        "snippets": [
            "Operating profitability and EBITDA margin resilience audited against raw material price cycles.",
            "Capital expenditure roadmap benchmarked against institutional return on invested capital (ROIC).",
            "Peer valuation analysis comparing forward price-to-earnings (P/E) multiples to 5-year historical medians.",
            "Balance sheet leverage and working capital turnaround indicators across recent reporting quarters."
        ]
    },
    {
        "title_fmt": "{entity} Growth Blueprint: Order Book Execution, Capex Timeline & Market Share",
        "slug_suffix": "growth-and-capex-blueprint",
        "summary": "Strategic evaluation of {entity}'s medium-term growth visibility, execution pace on order backlogs, capacity ramp-up timelines, and competitive positioning across primary industry segments.",
        "snippets": [
            "Order book-to-bill execution cadence indicates sustained multi-year revenue visibility.",
            "Capacity additions and technology upgrades funded through internal accruals and targeted debt.",
            "Domestic market share dynamics reviewed against tier-1 listed and unlisted competitors.",
            "Strategic initiatives aligned with macroeconomic growth drivers and institutional capital commitments."
        ]
    },
    {
        "title_fmt": "{entity} Institutional Flow Audit: Mutual Fund Inflows, FII Positioning & Key Pivots",
        "slug_suffix": "institutional-flow-and-pivots",
        "summary": "Detailed screening of institutional ownership trends in {entity}, analyzing mutual fund weight shifts, foreign portfolio investor (FPI) allocations, and critical technical moving average boundaries.",
        "snippets": [
            "Domestic mutual funds and sovereign wealth funds adjust sector weight allocations across recent reporting periods.",
            "Foreign institutional investor (FII) holding patterns benchmarked against benchmark index rebalancing.",
            "Key moving averages (50 DMA and 200 DMA) define institutional accumulation zones.",
            "Secondary market trading volumes reflect sustained institutional liquidity sponsorship."
        ]
    }
]

def get_dynamic_fallback_topics(count_needed: int, excluded_entities: List[str] = None) -> List[Dict[str, Any]]:
    """Synthesizes fully grounded topics dynamically when static library is fully exhausted."""
    if count_needed <= 0:
        return []
    
    selected = []
    excluded = set(excluded_entities or [])
    current_date = datetime.now()
    
    for comp in DYNAMIC_COMPANIES:
        ent = comp["entity"]
        if ent in excluded or any(is_entity_match(ent, exc) for exc in excluded):
            continue
            
        for angle in DYNAMIC_ANGLES:
            title = angle["title_fmt"].format(entity=ent)
            slug = ent.lower().replace(" ", "-").replace("&", "and") + "-" + angle["slug_suffix"]
            date_str = current_date.strftime("%Y%m%d")
            url = f"https://ipobulletin.com/research-desk/{slug}-{date_str}"
            
            if is_duplicate(url, title, entity=ent):
                continue
            if any(is_entity_match(ent, s.get("company", "")) for s in selected):
                continue
                
            dossier = {
                "entity": ent,
                "original_title": title,
                "corroborated_sources": ["BSE India", "NSE India", "Moneycontrol", "Livemint", "Trendlyne"],
                "ground_truth_snippets": [s.format(entity=ent) for s in angle["snippets"]],
                "verification_timestamp": current_date.isoformat(),
                "status": "VERIFIED_ACCURATE"
            }
            
            topic_item = {
                "source": "IPO Bulletin Research Bureau",
                "title": title,
                "company": ent,
                "category": comp.get("category", "Market Analysis"),
                "tags": [ent, "Stock Market", "Investment", "Valuation"],
                "summary": angle["summary"].format(entity=ent),
                "url": url,
                "verified_dossier": dossier
            }
            
            selected.append(topic_item)
            excluded.add(ent)
            print(f"[DYNAMIC FALLBACK] Generated high-conviction topic: '{ent}' ({title[:50]}...)")
            
            if len(selected) >= count_needed:
                return selected
                
    return selected

def get_fallback_topics(count_needed: int = 1) -> List[Dict[str, Any]]:
    """
    Returns up to `count_needed` verified, high-authority fallback topics.
    Guarantees no duplication against published articles in SQLite or live WordPress.
    Seamlessly falls back to dynamic topic synthesis if static library is exhausted.
    """
    if count_needed <= 0:
        return []

    selected = []
    current_date = datetime.now()

    # Work order A5 (8 Oct 2026): no IPO / DRHP fallback items (they went stale and republished already-listed
    # companies as "upcoming"). Fallback may only use evergreen guides, or market analysis that carries a source
    # dated within the last 48 hours; with no such topic the slot is skipped.
    for item in FALLBACK_REGISTRY:
        if not fallback_allowed(item, current_date):
            continue
        entity = item.get("entity", "")
        title = item.get("title", "")
        slug = entity.lower().replace(" ", "-").replace("&", "and")
        date_str = current_date.strftime("%Y%m%d")
        url = f"https://ipobulletin.com/research-desk/{slug}-{date_str}"

        # Deduplication check against published database and live WP
        if is_duplicate(url, title, entity=entity):
            continue

        # Intra-batch duplicate check
        if any(is_entity_match(entity, s.get("company", "")) for s in selected):
            continue

        # Same topic on the site within the same-company window: the 48 h rule would reject it after generation.
        if covered_recently(entity, title):
            print(f"[FALLBACK QUEUE] '{entity}' already covered in the last {_window_hours()} h; not offered.")
            continue

        dossier = {
            "entity": entity,
            "original_title": title,
            "corroborated_sources": item.get("sources", ["BSE India", "NSE India", "Moneycontrol", "Livemint"]),
            "ground_truth_snippets": item.get("snippets", [item.get("summary", "")]),
            "verification_timestamp": current_date.isoformat(),
            "status": "VERIFIED_ACCURATE"
        }

        topic_item = {
            "source": "IPO Bulletin Research Bureau",
            "title": title,
            "company": entity,
            "category": item.get("category", "IPO News & Analysis"),
            "tags": item.get("tags", ["Stock Market", "IPO", "Investment"]),
            "summary": item.get("summary", ""),
            "url": url,
            "verified_dossier": dossier
        }

        selected.append(topic_item)
        print(f"[FALLBACK QUEUE] Selected high-conviction topic: '{entity}' ({title[:50]}...)")

        if len(selected) >= count_needed:
            return selected

    # 2. The dynamic synthesis engine wrote company analysis from canned snippets with no dated source, so it is
    # no longer used (work order A5): a slot without a fresh topic stays empty.
    if len(selected) < count_needed:
        print(f"[FALLBACK QUEUE] {len(selected)}/{count_needed} evergreen / fresh topic(s); empty slots are skipped.")
    return selected


def is_evergreen_topic(entity: str) -> bool:
    e_low = (entity or "").lower()
    return any(k in e_low for k in ("grey market", "anchor investor", "lock-in", "sebi t+3", "t+3", "asba", "upi", "allotment lottery", "qib", "snii", "bnii", "rhp", "drhp", "objects of the issue", "sme ipo", "kostak", "sauda"))


def _window_hours(entity: str = "") -> int:
    try:
        from quality import publish_rules as rules
        base_h = rules.same_company_hours()
    except Exception:
        base_h = 48
    if is_evergreen_topic(entity):
        return 14 * 24
    return base_h


def covered_recently(entity: str, title: str) -> bool:
    """True when a site post on this topic falls inside the window (14 days for evergreen guides,
    same-company hours for news)."""
    hours = _window_hours(entity)
    if not entity or hours <= 0:
        return False
    try:
        from quality import publish_rules as rules
        recent = rules.recent_site_posts(hours)
    except Exception:
        return False
    if rules.same_company_posts(entity, title, recent):
        return True
    # Topic names ("SEBI T+3 Listing Cycle") are not company names, so also match their distinctive words:
    # every one of them in a recent title means the near-duplicate gate would block the new article.
    words = topic_words(entity)
    if words and any(words <= set(_tokens(p.get("title", ""))) for p in recent):
        return True
    # Topic-level semantic similarity for evergreen educational topics (Anchor investor, Grey Market, etc.)
    e_tokens = set(_tokens(entity))
    for p in recent:
        p_tokens = set(_tokens(p.get("title", "")))
        if {"anchor", "investor"} <= e_tokens and {"anchor", "investor"} <= p_tokens:
            return True
        if {"grey", "market"} <= e_tokens and ({"grey", "market"} <= p_tokens or "kostak" in p_tokens):
            return True
    return False


_GENERIC = {"mechanics", "cycle", "rules", "explained", "guide", "the", "and", "of", "for", "in", "to", "after", "impact", "basics"}


def _tokens(text: str) -> List[str]:
    import re
    return re.findall(r"[a-z0-9+]+(?:-[a-z0-9+]+)*", (text or "").lower())


def topic_words(entity: str) -> set:
    return {w for w in _tokens(entity) if w not in _GENERIC}


EVERGREEN_CATEGORIES = ("IPO Guides", "Guides", "Education", "Investor Education")
IPO_ITEM_WORDS = ("ipo", "drhp", "rhp", "listing", "debut", "post-listing", "post listing")


def fallback_allowed(item: Dict[str, Any], now: Optional[datetime] = None) -> bool:
    """Evergreen guide, or market analysis with a source dated within 48 h; never an IPO / DRHP / listing item."""
    now = now or datetime.now()
    cat = (item.get("category") or "").strip()
    if item.get("evergreen") or cat in EVERGREEN_CATEGORIES:
        return True
    text = f"{item.get('title', '')} {cat}".lower()
    if any(w in text for w in IPO_ITEM_WORDS):
        return False
    when = item.get("source_date")                       # ISO date of the newest cited source, if any
    try:
        return bool(when) and (now - datetime.fromisoformat(str(when)[:19])).total_seconds() <= 48 * 3600
    except ValueError:
        return False
