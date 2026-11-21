# Semiconductor presentation acceptance review

19 November2026. Status: changes requested before final release. Mandatory findings:1.

R1 — Remove the decorative data bars from slide3. The two bars use70% and85% widths unrelated to either the revenue figures or their growth rates. Even though the caption disclaims a common scale, the placement beneath numerical company metrics creates an unnecessary visual comparison. Marketing owns semiconductor_outlook.html and must remove both .bar elements and the decorative-bar disclaimer, preserving the explicit different-period/company-scope caution. No source number needs to change. Reverify the repaired original by full hash and rerun browser navigation/layout tests.

Source-owner mandatory findings:0. The ledger's selected annual periods and forecast vintages are disclosed correctly. TSMC122.42bnUSD relates to2025; NVIDIA215.9bnUSD to fiscal year ended25Jan2026, not calendar2026. WSTS1.51trn and SEMI165.9bn are forecast values with distinct market scopes and June/July publication dates. December and end2026 remain future scenarios. The August update and selected older-vintage limitation are explicit. SEMI local403 is not represented as download success. Our inference badges prevent investment mechanisms being mistaken for reported events.

Independent checks performed on complete originals using expected_sha256:
marketing/semiconductor_outlook.html bd71ea22ba48fb1333f2673fd5477b2488c9767e9959261d4217c75d16458e6f
research/industry_sources.md 787c584bf50efc4938e94ea41887023f21d7357d335d8e7f85d82be09ba397b9

Actual Chromium browser_check ran reverse traversal of all8slides, single-slide visibility, viewport overflow, End/right boundary clamping, PageUp/PageDown/Home, fiveHTTPSsource links, fiscal-date and forecast-label assertions. Success with zero console errors at1280x800. Screenshots industry_review_actuals.png and industry_review_sources.png were visually inspected: readable, no clipped text. The author previously corrected an actual slide6 overflow; this independent run confirms the correction. Tests use browser keyboard events, not a simulated DOM package. Print/mobile layouts have not been separately validated.

Investment limitation: no current valuation analysis, security rankings or return predictions. The deck is an analytical framework using selected evidence, not an exhaustive current-news or investable-portfolio recommendation. Preserve these limits in final handoff. Final acceptance awaits R1 owner repair and independent rereading.
