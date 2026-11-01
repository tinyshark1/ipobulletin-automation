# N36-3 / N36B API-vs-Page Resolution and Data Completeness Audit

Audited against live bridge `/wp-json/ipob/v1/ipo-data` (55 active curated rows) and live WordPress company terms.

### Failure Criteria (per N36B requirements):
1. **Resolution Failure:** Row is marked `FAIL` if the resolver fails (`none`) and falls back to stale post meta.
2. **Blank Data Gap:** Row is marked `FAIL` if any compared field (`price_band`, `dates`, `exchange`) is blank/empty on both sides because the API has no value.
3. **Discrepancy:** Row is marked `FAIL` if the page displays a value the API does not possess.
4. **Empty Exchange Flag:** Empty exchange fields are flagged with `[Empty - FLAG]` and marked `FAIL`.

### Summary Counts:
- **Total Bridge IPOs Evaluated:** 55
- **PASS:** 12
- **FAIL:** 43
- **Resolved by exact slug:** 49
- **Resolved by alias map:** 1
- **Resolved by company name:** 5
- **Unresolved (none):** 0
- **Empty Exchange count:** 32
- **Missing Dates count:** 38
- **Missing Price Band count:** 3

| IPO | API slug | Resolved by | Price band (API vs page) | Dates (API vs page) | Status (API vs page) | Issue Price / Band Top | Exchange (API vs page) | GMP shown? | Result | Notes / Root Cause |
|---|---|---|---|---|---|---|---|---|---|---|
| Paras Healthcare Limited | `paras-healthcare` | exact | ₹660 to ₹693 vs ₹660 to ₹693 | 2026-10-21 to 2026-10-23 vs 2026-10-21 to 2026-10-23 | listed vs listed | Issue price: ₹693 | NSE vs NSE | None (Listed: close ₹706, 1.88%) | **PASS** | All compared fields present and matched |
| Bombay Coated and Special Steels Limited | `bombay-coated-and-special-steels` | exact | ₹78 to ₹82 vs ₹78 to ₹82 | 2026-10-29 to 2026-11-02 vs 2026-10-29 to 2026-11-02 | bidding vs bidding | Price band top: ₹82 | NSE vs NSE | ₹10 | **PASS** | All compared fields present and matched |
| HGS (India) Limited | `hgs` | exact | ₹114 to ₹120 vs ₹114 to ₹120 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | bidding vs bidding | Price band top: ₹120 | NSE vs NSE | ₹30 | **PASS** | All compared fields present and matched |
| Maxwell Engineering Solutions Limited | `maxwell-engineering-solutions` | exact | ₹150 to ₹158 vs ₹150 to ₹158 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | bidding vs bidding | Price band top: ₹158 | NSE vs NSE | ₹70 | **PASS** | All compared fields present and matched |
| Vedant Poly Fabs Limited | `vedant-poly-fabs` | exact | ₹88 to ₹94 vs ₹88 to ₹94 | 2026-11-02 to 2026-11-04 vs 2026-11-02 to 2026-11-04 | upcoming vs upcoming | — | NSE vs NSE | ₹2.12 | **PASS** | All compared fields present and matched |
| TNA Solutions | `tna-solutions` | exact | ₹70 vs ₹70 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Paramount Syntex | `paramount-syntex` | exact | ₹127 vs ₹127 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Acme India Industries | `acme-india-industries` | exact | ₹196 vs ₹196 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | ₹43 | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Sollfege Smart Electronics | `sollfege-smart-electronics` | exact | ₹55 vs ₹55 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| SJP Ultrasonic | `sjp-ultrasonic` | exact | ₹67 vs ₹67 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Shree TNB Polymers | `shree-tnb-polymers` | exact | ₹53 vs ₹53 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Dove Soft | `dove-soft` | exact | ₹111 vs ₹111 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Omara Ventures India | `omara-ventures-india` | exact | ₹311 vs ₹311 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| EverestIMS Technologies | `everestims-technologies` | exact | ₹85 vs ₹85 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Black Opal Consultants | `black-opal-consultants` | exact | ₹197 vs ₹197 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Vans Electroengineerings | `vans-electroengineerings` | exact | ₹118 vs ₹118 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Shivchem Agro | `shivchem-agro` | exact | ₹62 vs ₹62 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Pind Hospitality | `pind-hospitality` | exact | ₹99 vs ₹99 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Dudani Retail | `dudani-retail` | exact | ₹29 vs ₹29 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Sai Urja Indo | `sai-urja-indo` | exact | ₹113 vs ₹113 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Peshwa Wheat | `peshwa-wheat` | exact | ₹101 vs ₹101 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Roopa Screen | `roopa-screen` | exact | ₹64 vs ₹64 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| S.K.Offset | `s-k-offset` | name | ₹125 vs ₹125 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Liqvd Digital | `liqvd-digital` | exact | ₹54 vs ₹54 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Unitec Fibres | `unitec-fibres` | exact | ₹88 vs ₹88 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Himalaya Nutravedics | `himalaya-nutravedics` | exact | ₹106 vs ₹106 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | No quote yet | **FAIL** | Bidding dates blank on both sides (missing in API) |
| Anand Seamless | `anand-seamless` | exact | ₹72 vs ₹72 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Robokidz Eduventures | `robokidz-eduventures` | exact | ₹106 vs ₹106 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| FX Multitech | `fx-multitech` | exact | ₹116 vs ₹116 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Vivekanand Cotspin | `vivekanand-cotspin` | exact | ₹37 vs ₹37 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Nityas Gems | `nityas-gems` | exact | ₹75 vs ₹75 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | No quote yet | **FAIL** | Bidding dates blank on both sides (missing in API) |
| Shah Investor's | `shah-investor-s` | exact | ₹167 vs ₹167 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | No quote yet | **FAIL** | Bidding dates blank on both sides (missing in API) |
| German Green Steel | `german-green-steel` | exact | ₹139 vs ₹139 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | No quote yet | **FAIL** | Bidding dates blank on both sides (missing in API) |
| R.K.Fashion | `r-k-fashion` | exact | ₹82 vs ₹82 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | No quote yet | **FAIL** | Bidding dates blank on both sides (missing in API) |
| Papadmalji Agro | `papadmalji-agro` | exact | ₹72 vs ₹72 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | No quote yet | **FAIL** | Bidding dates blank on both sides (missing in API) |
| Acme Universal | `acme-universal` | exact | ₹71 vs ₹71 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| M. K. Sons Fine Jewels Limited | `m-k-sons-fine-jewels` | name | ₹153 to ₹162 vs ₹153 to ₹162 | 2026-10-28 to 2026-10-30 vs 2026-10-28 to 2026-10-30 | closed vs closed | Issue price: ₹162 | NSE vs NSE | ₹8.75 | **PASS** | All compared fields present and matched |
| SFC Environmental Technologies Limited | `sfc-environmental-technologies` | exact | ₹313 to ₹330 vs ₹313 to ₹330 | 2026-10-27 to 2026-10-29 vs 2026-10-27 to 2026-10-29 | closed vs closed | Issue price: ₹330 | NSE vs NSE | ₹22.75 | **PASS** | All compared fields present and matched |
| BLS Polymers Limited | `bls-polymers` | exact | ₹142 to ₹150 vs ₹142 to ₹150 | 2026-10-27 to 2026-10-29 vs 2026-10-27 to 2026-10-29 | closed vs closed | Issue price: ₹150 | NSE vs NSE | ₹68.5 | **PASS** | All compared fields present and matched |
| EAAA India Alternatives Limited | `eaaa-india-alternatives` | exact | ₹1585 to ₹1665 vs ₹1585 to ₹1665 | 2026-10-26 to 2026-10-28 vs 2026-10-26 to 2026-10-28 | closed vs closed | Issue price: ₹1665 | NSE vs NSE | ₹52.5 | **PASS** | All compared fields present and matched |
| Jio Platforms Limited | `jio-platform` | alias | ₹1119 vs ₹1119 | 2026-10-21 to 2026-10-23 vs 2026-10-21 to 2026-10-23 | listed vs listed | Issue price: ₹1119 | NSE vs NSE | None (Listed: close ₹1369, 22.34%) | **PASS** | All compared fields present and matched |
| Maxwell Engineering | `maxwell-engineering` | exact | ₹158 vs ₹158 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | ₹70 | **FAIL** | Bidding dates blank on both sides (missing in API) |
| Shellz India | `shellz-india` | exact | ₹179 vs ₹179 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | ₹7 | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Johnsoncab Electricals | `johnsoncab-electricals` | exact | ₹200 vs ₹200 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | ₹5 | **FAIL** | Exchange empty in API/bridge |
| Ajwa Projects | `ajwa-projects` | exact | ₹203 vs ₹203 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | ₹3 | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Zetwerk | `zetwerk` | exact | ₹151 vs ₹151 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | ₹1.2 | **FAIL** | Bidding dates blank on both sides (missing in API) |
| Core4 Engineers | `core4-engineers` | name | ₹93 vs ₹93 | [Blank] vs [Blank] | upcoming vs upcoming | — | NSE vs NSE | No quote yet | **FAIL** | Bidding dates blank on both sides (missing in API) |
| Wiscon Industries | `wiscon-industries` | exact | ₹204 vs ₹204 | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge, Bidding dates blank on both sides (missing in API) |
| Antala Industries | `antala-industries` | exact | ₹67 vs ₹67 | 2026-10-29 to 2026-11-02 vs 2026-10-29 to 2026-11-02 | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge |
| Vectras Enprocon | `vectras-enprocon` | exact | ₹105 vs ₹105 | 2026-10-30 to 2026-11-03 vs 2026-10-30 to 2026-11-03 | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | No quote yet | **FAIL** | Exchange empty in API/bridge |
| National Stock Exchange of India Limited | `national-stock-exchange-of-india` | exact | [Blank] vs [Blank] | 2026-09-17 to 2026-09-21 vs 2026-09-17 to 2026-09-21 | closed vs closed | — | NSE vs NSE | No quote yet | **FAIL** | Price band blank on both sides (missing in API) |
| Rays of Belief Limited- For Profit Social Enterprise (FPSE) | `rays-of-belief-for-profit-social-enterprise` | name | [Blank] vs [Blank] | 2026-09-01 to 2026-09-03 vs 2026-09-01 to 2026-09-03 | closed vs closed | — | NSE vs NSE | No quote yet | **FAIL** | Price band blank on both sides (missing in API) |
| SMC Global Securities Limited | `smc-global-securities` | name | ₹1000 vs ₹1000 | 2026-10-05 to 2026-10-09 vs 2026-10-05 to 2026-10-09 | closed vs closed | Issue price: ₹1000 | NSE vs NSE | No quote yet | **PASS** | All compared fields present and matched |
| Grace Cancer Foundation - ZCZP | `grace-cancer-foundation-zczp` | exact | ₹10 vs ₹10 | 2026-10-07 to 2026-10-09 vs 2026-10-07 to 2026-10-09 | closed vs closed | Issue price: ₹10 | NSE vs NSE | No quote yet | **PASS** | All compared fields present and matched |
| Carver Roboweld | `carver-roboweld` | exact | [Blank] vs [Blank] | [Blank] vs [Blank] | upcoming vs upcoming | — | [Empty - FLAG] vs [Empty - FLAG] | ₹5 | **FAIL** | Exchange empty in API/bridge, Price band blank on both sides (missing in API), Bidding dates blank on both sides (missing in API) |