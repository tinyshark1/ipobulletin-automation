# N36-3 API-vs-Page Resolution and Rendering Audit

Audited against live bridge `/wp-json/ipob/v1/ipo-data` (55 curated active rows) and direct API `https://api.ipobulletin.com/api/v1/ipos` (83 raw rows).

**Summary Counts:**
- **Total Bridge IPOs Evaluated:** 55
- **PASS:** 55
- **FAIL:** 0
- **Resolved by exact slug:** 49
- **Resolved by alias map:** 1
- **Resolved by normalized company name:** 5
- **Unresolved (none / fallback to stale post meta):** 0

| IPO | API slug | Resolved by | Price band (API vs page) | Open/Close (API vs page) | Status (API vs page) | Issue Price / Band Top | Exchange | GMP shown? | Result |
|---|---|---|---|---|---|---|---|---|---|
| Paras Healthcare Limited | `paras-healthcare` | exact | ₹660 to ₹693 vs ₹660 to ₹693 | 2026-10-21 to 2026-10-23 vs 2026-10-21 to 2026-10-23 | listed vs listed | Issue price: ₹693 | NSE | ₹13 | PASS |
| Bombay Coated and Special Steels Limited | `bombay-coated-and-special-steels` | exact | ₹78 to ₹82 vs ₹78 to ₹82 | 2026-10-29 to 2026-11-02 vs 2026-10-29 to 2026-11-02 | bidding vs bidding | Price band top: ₹82 | NSE | ₹10 | PASS |
| HGS (India) Limited | `hgs` | exact | ₹114 to ₹120 vs ₹114 to ₹120 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | bidding vs bidding | Price band top: ₹120 | NSE | ₹30 | PASS |
| Maxwell Engineering Solutions Limited | `maxwell-engineering-solutions` | exact | ₹150 to ₹158 vs ₹150 to ₹158 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | bidding vs bidding | Price band top: ₹158 | NSE | ₹70 | PASS |
| Vedant Poly Fabs Limited | `vedant-poly-fabs` | exact | ₹88 to ₹94 vs ₹88 to ₹94 | 2026-11-02 to 2026-11-04 vs 2026-11-02 to 2026-11-04 | upcoming vs upcoming | — | NSE | ₹2.125 | PASS |
| TNA Solutions | `tna-solutions` | exact | ₹70 vs ₹70 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Paramount Syntex | `paramount-syntex` | exact | ₹127 vs ₹127 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Acme India Industries | `acme-india-industries` | exact | ₹196 vs ₹196 |  to  vs  to  | upcoming vs upcoming | — |  | ₹43 | PASS |
| Sollfege Smart Electronics | `sollfege-smart-electronics` | exact | ₹55 vs ₹55 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| SJP Ultrasonic | `sjp-ultrasonic` | exact | ₹67 vs ₹67 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Shree TNB Polymers | `shree-tnb-polymers` | exact | ₹53 vs ₹53 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Dove Soft | `dove-soft` | exact | ₹111 vs ₹111 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Omara Ventures India | `omara-ventures-india` | exact | ₹311 vs ₹311 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| EverestIMS Technologies | `everestims-technologies` | exact | ₹85 vs ₹85 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Black Opal Consultants | `black-opal-consultants` | exact | ₹197 vs ₹197 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Vans Electroengineerings | `vans-electroengineerings` | exact | ₹118 vs ₹118 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Shivchem Agro | `shivchem-agro` | exact | ₹62 vs ₹62 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Pind Hospitality | `pind-hospitality` | exact | ₹99 vs ₹99 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Dudani Retail | `dudani-retail` | exact | ₹29 vs ₹29 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Sai Urja Indo | `sai-urja-indo` | exact | ₹113 vs ₹113 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Peshwa Wheat | `peshwa-wheat` | exact | ₹101 vs ₹101 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Roopa Screen | `roopa-screen` | exact | ₹64 vs ₹64 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| S.K.Offset | `s-k-offset` | name | ₹125 vs ₹125 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Liqvd Digital | `liqvd-digital` | exact | ₹54 vs ₹54 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Unitec Fibres | `unitec-fibres` | exact | ₹88 vs ₹88 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Himalaya Nutravedics | `himalaya-nutravedics` | exact | ₹106 vs ₹106 |  to  vs  to  | upcoming vs upcoming | — | NSE | No quote yet | PASS |
| Anand Seamless | `anand-seamless` | exact | ₹72 vs ₹72 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Robokidz Eduventures | `robokidz-eduventures` | exact | ₹106 vs ₹106 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| FX Multitech | `fx-multitech` | exact | ₹116 vs ₹116 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Vivekanand Cotspin | `vivekanand-cotspin` | exact | ₹37 vs ₹37 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Nityas Gems | `nityas-gems` | exact | ₹75 vs ₹75 |  to  vs  to  | upcoming vs upcoming | — | NSE | No quote yet | PASS |
| Shah Investor's | `shah-investor-s` | exact | ₹167 vs ₹167 |  to  vs  to  | upcoming vs upcoming | — | NSE | No quote yet | PASS |
| German Green Steel | `german-green-steel` | exact | ₹139 vs ₹139 |  to  vs  to  | upcoming vs upcoming | — | NSE | No quote yet | PASS |
| R.K.Fashion | `r-k-fashion` | exact | ₹82 vs ₹82 |  to  vs  to  | upcoming vs upcoming | — | NSE | No quote yet | PASS |
| Papadmalji Agro | `papadmalji-agro` | exact | ₹72 vs ₹72 |  to  vs  to  | upcoming vs upcoming | — | NSE | No quote yet | PASS |
| Acme Universal | `acme-universal` | exact | ₹71 vs ₹71 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| M. K. Sons Fine Jewels Limited | `m-k-sons-fine-jewels` | name | ₹153 to ₹162 vs ₹153 to ₹162 | 2026-10-28 to 2026-10-30 vs 2026-10-28 to 2026-10-30 | closed vs closed | Issue price: ₹162 | NSE | ₹8.75 | PASS |
| SFC Environmental Technologies Limited | `sfc-environmental-technologies` | exact | ₹313 to ₹330 vs ₹313 to ₹330 | 2026-10-27 to 2026-10-29 vs 2026-10-27 to 2026-10-29 | closed vs closed | Issue price: ₹330 | NSE | ₹22.75 | PASS |
| BLS Polymers Limited | `bls-polymers` | exact | ₹142 to ₹150 vs ₹142 to ₹150 | 2026-10-27 to 2026-10-29 vs 2026-10-27 to 2026-10-29 | closed vs closed | Issue price: ₹150 | NSE | ₹68.5 | PASS |
| EAAA India Alternatives Limited | `eaaa-india-alternatives` | exact | ₹1585 to ₹1665 vs ₹1585 to ₹1665 | 2026-10-26 to 2026-10-28 vs 2026-10-26 to 2026-10-28 | closed vs closed | Issue price: ₹1665 | NSE | ₹52.5 | PASS |
| Jio Platforms Limited | `jio-platform` | alias | ₹1119 vs ₹1119 | 2026-10-21 to 2026-10-23 vs 2026-10-21 to 2026-10-23 | listed vs listed | Issue price: ₹1119 | NSE | ₹248.5 | PASS |
| Maxwell Engineering | `maxwell-engineering` | exact | ₹158 vs ₹158 |  to  vs  to  | upcoming vs upcoming | — | NSE | ₹70 | PASS |
| Shellz India | `shellz-india` | exact | ₹179 vs ₹179 |  to  vs  to  | upcoming vs upcoming | — |  | ₹7 | PASS |
| Johnsoncab Electricals | `johnsoncab-electricals` | exact | ₹200 vs ₹200 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | upcoming vs upcoming | — |  | ₹5 | PASS |
| Ajwa Projects | `ajwa-projects` | exact | ₹203 vs ₹203 |  to  vs  to  | upcoming vs upcoming | — |  | ₹3 | PASS |
| Zetwerk | `zetwerk` | exact | ₹151 vs ₹151 |  to  vs  to  | upcoming vs upcoming | — | NSE | ₹1.2 | PASS |
| Core4 Engineers | `core4-engineers` | name | ₹93 vs ₹93 |  to  vs  to  | upcoming vs upcoming | — | NSE | No quote yet | PASS |
| Wiscon Industries | `wiscon-industries` | exact | ₹204 vs ₹204 |  to  vs  to  | upcoming vs upcoming | — |  | No quote yet | PASS |
| Antala Industries | `antala-industries` | exact | ₹67 vs ₹67 | 2026-10-29 to 2026-11-02 vs 2026-10-29 to 2026-11-02 | upcoming vs upcoming | — |  | No quote yet | PASS |
| Vectras Enprocon | `vectras-enprocon` | exact | ₹105 vs ₹105 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | upcoming vs upcoming | — |  | No quote yet | PASS |
| National Stock Exchange of India Limited | `national-stock-exchange-of-india` | exact |  vs  | 2026-09-17 to 2026-09-21 vs 2026-09-17 to 2026-09-21 | closed vs closed | — | NSE | No quote yet | PASS |
| Rays of Belief Limited- For Profit Social Enterprise (FPSE) | `rays-of-belief-for-profit-social-enterprise` | name |  vs  | 2026-09-01 to 2026-09-03 vs 2026-09-01 to 2026-09-03 | closed vs closed | — | NSE | No quote yet | PASS |
| SMC Global Securities Limited | `smc-global-securities` | name | ₹1000 vs ₹1000 | 2026-10-05 to 2026-10-09 vs 2026-10-05 to 2026-10-09 | closed vs closed | Issue price: ₹1000 | NSE | No quote yet | PASS |
| Grace Cancer Foundation - ZCZP | `grace-cancer-foundation-zczp` | exact | ₹10 vs ₹10 | 2026-10-07 to 2026-10-09 vs 2026-10-07 to 2026-10-09 | closed vs closed | Issue price: ₹10 | NSE | No quote yet | PASS |
| Carver Roboweld | `carver-roboweld` | exact |  vs  |  to  vs  to  | upcoming vs upcoming | — |  | ₹5 | PASS |