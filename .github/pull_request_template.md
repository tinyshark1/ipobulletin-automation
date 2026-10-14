## Pull Request Checklist

### 1. Test Verification
- [ ] Full local test suite run completed (`python -m pytest tests/ -q`)
- **Test Count**: `___ passed, ___ failed, ___ skipped` (out of ~534 total tests)
- **Local run only**: Confirmed no GitHub Actions runs triggered for testing

### 2. DO NOT TOUCH List Verification
- [ ] Confirmed `main` branch was not pushed to directly (PR only, Raj merges)
- [ ] Confirmed no secrets, keys, or tokens read, printed, or changed
- [ ] Confirmed `DAILY_POST_CAP` not raised above 15 (target 10)
- [ ] Confirmed publishing safety switches untouched (register gate, date grounding, `FRESH_HOURS`, `SAME_COMPANY_HOURS`, quality gate, daily audit)
- [ ] Confirmed no content permanently deleted (draft + 301 retire flow only)
- [ ] Confirmed no WordPress admin plugin/theme modifications on live site
- [ ] Confirmed no subscriber email or DNS changes
- [ ] Confirmed exactly one GA4 tag (`GT-T5JNTPMZ`)

### 3. What Changed
<!-- Detailed, bulleted explanation of changes made -->

### 4. How to Verify
<!-- Concrete commands and live URL checks to verify the change -->

### 5. Screenshots / Live Links / Output
<!-- Proof of testing, command outputs, or links -->

### 6. Rollback Steps
<!-- Step-by-step instructions to revert if anything breaks -->
