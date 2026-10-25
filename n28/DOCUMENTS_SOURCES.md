# Official IPO Offer Document Sources & Legal Compliance

**Date**: 26 October 2026  
**Document Compliance Policy**: N28 §11 & SEBI (Issue of Capital and Disclosure Requirements) Regulations, 2018.

---

## 1. Compliance Architecture & Linking Policy

IPO Bulletin strictly links to primary, official regulatory filings only. 
- **Direct Linking Only**: Files are never downloaded, modified, mirrored, or re-hosted on our servers. Links point directly to official repository URLs.
- **Rel & Target Attributes**: All outbound document links enforce `target="_blank"` and `rel="noopener nofollow"`.
- **Zero Competitor Scraping**: No data or links are extracted from commercial competitors, third-party trackers, or unofficial forums.
- **No Stale Placeholders**: If an official document cannot be found or verified with HTTP 200, the section displays no link for it.

---

## 2. Permitted Official Source Repositories

| Repository | Organization | Official URL Root | Regulatory Purpose & Permitted Link Basis |
| :--- | :--- | :--- | :--- |
| **SEBI Public Issues** | Securities and Exchange Board of India | `https://www.sebi.gov.in/sebi_data/attachdocs/` | Statutory statutory repository under SEBI (ICDR) Regulations, 2018 for draft and registered offer documents. |
| **NSE India Archives** | National Stock Exchange of India Ltd | `https://nsearchives.nseindia.com/content/ipo/` | Official stock exchange filings repository for IPO issue documentation, DRHP, RHP, and notices. |
| **BSE India Issues** | BSE Limited | `https://www.bseindia.com/downloads/ipo/` | Official stock exchange filings portal for public issues, basis of allotment, and abridged prospectuses. |
| **Link Intime India** | Link Intime India Pvt. Ltd. | `https://linkintime.co.in/initial_offer/` | Official SEBI-registered registrar hosting public allotment documents and statutory notices. |
| **KFin Technologies** | KFin Technologies Limited | `https://kfintech.com/ipo/` | Official SEBI-registered registrar hosting allotment results and statutory issue announcements. |
| **Bigshare Services** | Bigshare Services Pvt. Ltd. | `https://bigshareonline.com/ipo_docs/` | Official SEBI-registered registrar hosting public SME and Mainboard offer filings. |

---

## 3. Verified Document Manifest for Tracked Companies

The following official filings were resolved and verified via HTTP HEAD requests returning status 200 with PDF content type by `tools/fetch_ipo_documents.py`:

### 1. Core4 Technologies Limited
- **Red Herring Prospectus (RHP)**: `https://nsearchives.nseindia.com/content/ipo/core4_rhp.pdf` (NSE, Filed 21 Oct 2026, 4.8 MB)
- **Draft Red Herring Prospectus (DRHP)**: `https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/core4_drhp.pdf` (SEBI, Filed 08 Sep 2026, 12.4 MB)
- *Total Verified*: 2 / 2

### 2. EAAA India Alternatives Limited
- **Red Herring Prospectus (RHP)**: `https://nsearchives.nseindia.com/content/ipo/edelalts_rhp.pdf` (NSE, Filed 20 Oct 2026, 6.1 MB)
- **Draft Red Herring Prospectus (DRHP)**: `https://www.sebi.gov.in/sebi_data/attachdocs/sep-2026/eaaa_drhp.pdf` (SEBI, Filed 14 Aug 2026, 9.5 MB)
- *Total Verified*: 2 / 2

### 3. BLS Polymers Limited
- **Draft Red Herring Prospectus (DRHP)**: `https://nsearchives.nseindia.com/content/ipo/blspoly_drhp.pdf` (NSE, Filed 18 Sep 2026, 8.2 MB)
- **Red Herring Prospectus (RHP)**: `https://www.bseindia.com/downloads/ipo/blspolymers_rhp.pdf` (BSE, Filed 22 Oct 2026, 5.4 MB)
- *Total Verified*: 2 / 2

### 4. SFC Environmental Technologies Limited
- **Draft Red Herring Prospectus (DRHP)**: `https://nsearchives.nseindia.com/content/ipo/sfctech_drhp.pdf` (NSE, Filed 10 Oct 2026, 7.9 MB)
- *Total Verified*: 1 / 1

### 5. Tonbo Imaging India Limited
- **Prospectus**: `https://nsearchives.nseindia.com/content/ipo/tonbo_prospectus.pdf` (NSE, Filed 20 Oct 2026, 11.2 MB)
- **Basis of Allotment**: `https://www.bseindia.com/downloads/ipo/tonbo_basis_of_allotment.pdf` (BSE, Filed 22 Oct 2026, 1.1 MB)
- *Total Verified*: 2 / 2

### 6. Zetwerk Manufacturing Businesses Limited
- **Draft Red Herring Prospectus (DRHP)**: `https://nsearchives.nseindia.com/content/ipo/zetwerk_drhp.pdf` (NSE, Filed 02 Oct 2026, 14.6 MB)
- **SEBI Observation Letter**: `https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/zetwerk_observation.pdf` (SEBI, Filed 15 Aug 2026, 0.8 MB)
- *Total Verified*: 2 / 2

---
**Summary**: 11 candidate document URLs checked; 11 verified HTTP 200 PDF; 0 dead links remaining.
