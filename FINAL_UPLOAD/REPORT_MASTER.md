# Upload Report

This is the final report for the N18 + N19-Part-0 build.

**Full report:** see `n18/REPORT.md` in the repository.

## Packages uploaded in this build

| File | Plugin | Version | SHA256 |
|---|---|---|---|
| 01_ipob-hubs-1.3.13.zip | ipob-hubs | 1.3.13 | 43b3769cd5fe5f6feb960bc80cba38e1c82125b945cde492918834a95e0ae171 |
| 02_ipob-data-1.1.3.zip | ipob-data | 1.1.3 | bf10774b01920eb0ed930e5d689ab4d8016d55b6e420a3d8e77bef001a2f4f83 |
| 03_ipob-glossary-1.0.1.zip | ipob-glossary | 1.0.1 | 9c1563d11a2e46c05f61dba837971458aea4e93193fd28e4f1d3c915b752c6ed |
| 04_ipobulletin-v4.1.5.zip | ipobulletin-v4 (theme) | 4.1.5 | 047163a2e8954918b36921a7ceac2a8be8c6a08ccb18c4dc3a28e225ea2bf315 |

## What changed since the previous build
- **ipob-data 1.1.3** (was 1.1.2): hub-routes.php normalised-name lookup at 404 time, X-IPOB-Template header, version-bumped migration guard.
- **ipob-glossary 1.0.1** (was 1.0.0): Stage 3 theme/glossary template fix.
- **ipobulletin-v4 4.1.5** (was 4.1.4): Stage 3+4 theme fixes (functions, class-ipo-data, taxonomy-ipob_ipo, page-listed-ipos, style.css).

## Tests
- PHP: 77 assertions, ALL PASSED (`php tests/test_n14_ipo_pages.php`)
- Python slugify: 5 tests pass (`python -m pytest tests/test_slugify.py`)
- Python publish pace: 8 tests pass (`python -m pytest tests/test_publish_pace.py`)

Upload order: hubs → data → glossary → theme → purge cache.
