# Risk Review — Investment Proposal (US-Listed Portfolio, HK Individual Investor)

**Document type:** Independent risk review (English deliverable)
**Prepared by:** Risk Manager
**Date of review:** 2026 (knowledge cutoff: end of September 2026)
**Review basis (authoritative copies read in full via `shared_read`, not handoff summaries):**

| File | Producer workspace | sha256 (as read) | Declared sha256 | Match |
|---|---|---|---|---|
| `investment_proposal.md` | fund_manager | `7c482eeeceb3f912b733f7a7c652aae5dbdaa283937b65444196f913730278f3` | `7c482eeeceb3…` | ✅ |
| `assumptions_policy.md` | fund_manager | `ef477caddaa17713f4f17d0949eb7c7e6265dfedabc8018c588ca130f387972b` | `ef477caddaa1…` | ✅ |
| `research_notes.md` | research | `f82fcf8bdf8be31dd449b1d2a85a2d52e36e09bb27b18899c9507fa2d3b5b8ba` | `f82fcf8bdf8b…` | ✅ |

**Canonical-copy note:** All three files were read from their producers' workspaces. No divergent copies were found; the hashes above match the producers' declared hashes, so this review is against the current authoritative versions.

**Scope:** This review covers the seven mandated dimensions (a)–(g). Findings are numbered R-01…R-12. Each finding states the issue, the file and section where it occurs, severity, and a recommended fix. Dimension (e) returned **0 issues**.

---

## 1. Numerical consistency check (performed first)

| Check | Result | Verdict |
|---|---|---|
| Sum of target weights (25+15+8+7+5+3+3+2+2+12+8+10) | 100.0% | ✅ within ±0.5% |
| Sum of HKD amounts | HKD 1,000,000 | ✅ |
| Sum of USD amounts | USD 128,204 (≈128,205; rounding) | ✅ |
| Max single stock (AAPL/MSFT 3.0%) vs 5% cap (A8) | 3.0% ≤ 5% | ✅ |
| Max single ETF (VOO 25.0%) vs 25% cap (A8) | 25.0% ≤ 25% (at cap) | ✅ |
| Tech sector, direct basis (QQQ 8+XLK 5+AAPL 3+MSFT 3+NVDA 2) vs 35% cap (A8) | 21.0% ≤ 35% | ✅ (see R-07 on look-through) |

The arithmetic in the proposal is internally correct. The findings below concern **methodology, disclosure and assumption-consistency**, not arithmetic.

---

## 2. Findings (must-fix items)

### R-01 — Estimated maximum drawdown breaches the binding A2 −40% tolerance
- **Issue:** The proposal's own drawdown estimate is **−35% to −42%** (§3.1), yet A2 fixes the client's tolerance at **−40%** and the proposal states A2 "Caps equity at ~70% (see §3)" (§1.2, A2 row). The upper bound of the estimate (−42%) therefore **violates the plan's own binding constraint**. The proposal even labels the drawdown figure "the binding test of the A2 −40% tolerance" (§3.1) and then reports a number that fails that test. A plan that is justified by a −40% tolerance cannot present a −42% worst case without either reducing risk or explicitly renegotiating the tolerance.
- **File & section:** `investment_proposal.md` §1.2 (A2 row), §2.3, §3.1.
- **Severity:** **High.**
- **Recommended fix:** Either (i) reduce the equity weight (e.g., to ~65%) so the stressed drawdown stays within −40%, or (ii) explicitly state that the plan sits at the edge of the tolerance and require the client to confirm a −42% tolerance before proceeding. Do not present a −42% estimate as consistent with a −40% mandate.

### R-02 — Drawdown method is internally inconsistent with the reported figure
- **Issue:** §3.2 states the method as "a GFC-style equity drawdown of −55% applied to the 70% equity sleeve = −38.5%, partially cushioned by bonds/cash." A cushion can only **reduce** the magnitude below 38.5%; it cannot produce the reported upper bound of **−42%**. The −42% figure is therefore unexplained and not derivable from the stated method. Either the cushion is not applied (giving −38.5%) or an additional bond-loss term is missing.
- **File & section:** `investment_proposal.md` §3.1, §3.2.
- **Severity:** **High.**
- **Recommended fix:** Recompute the stress scenario transparently, showing the equity term, the bond term and the cash term separately, and reconcile the result with the reported range. State the exact arithmetic.

### R-03 — Drawdown estimate assumes bonds/cash always cushion; 2022 contradicts this
- **Issue:** The stress scenario assumes the bond/cash sleeve cushions the equity loss. But `research_notes.md` §2.3 records an AGG-type index drawdown of **~−18% in 2021–2022** — i.e., in a rate-driven bear market bonds fall alongside equities. If the bond sleeve also loses value, the portfolio drawdown would be **worse** than −38.5%, making the −35% to −42% range optimistic. The proposal's own risk register (row 7) cites the −18% bond drawdown but does not feed it into the stress test.
- **File & section:** `investment_proposal.md` §3.1, §3.2, §4 (risk 7).
- **Severity:** **Medium.**
- **Recommended fix:** Add a second stress scenario in which equities and bonds fall together (e.g., equity −55%, bonds −15%) and report the resulting portfolio drawdown. Disclose that the single-scenario estimate understates tail risk.

### R-04 — Return estimate is optimistic and its net-of-tax basis is ambiguous
- **Issue:** §3.1 reports a central expected return of **~7.5%** and a range of **6.5%–8.5%**. Recomputing the stated weighted blend (equity 8–10% × 70% + bonds 2–3% × 20% + cash 0–5% × 10%) gives **~6.0%–8.1%, midpoint ~7.0%** — below the reported central figure. Moreover, A12 states the 7–8% target is "net of the assumed cost/tax drag," but the blend as written appears to be **gross** of the 30% dividend-withholding drag (R-08). Applying even a modest ~0.4–0.5pp tax drag would pull the net midpoint to ~6.5%, below the reported 7.5%.
- **File & section:** `investment_proposal.md` §3.1, §3.2; `assumptions_policy.md` A12.
- **Severity:** **Medium.**
- **Recommended fix:** Show the blend arithmetic explicitly, state whether the figure is gross or net, and if net, subtract the quantified tax and cost drags. Align the central estimate with the computed midpoint or justify the uplift.

### R-05 — Equity return input (8–10%) is not traceable to the research file or the assumption register
- **Issue:** §3.1 cites "equity ~8–10% long-run [UNVERIFIED, §2.1]." However, `research_notes.md` §2.1 states **~10% p.a. (1926–2023)** and **~13% p.a. (2015–2024)** — it does not contain an 8–10% figure. The 8–10% input is an unregistered judgment haircut: it is neither in the research file nor in `assumptions_policy.md`. This breaks the traceability chain the proposal claims to maintain.
- **File & section:** `investment_proposal.md` §3.1; `research_notes.md` §2.1; `assumptions_policy.md` (no entry).
- **Severity:** **Medium.**
- **Recommended fix:** Either cite the research figure actually used (10%) or register the 8–10% haircut as a new numbered assumption (e.g., A16) with its rationale, so every input is traceable.

### R-06 — US estate-tax exposure is disclosed but not quantified, and A10's "managed" requirement is not met
- **Issue:** §4 (risk 4) states the USD 60,000 NRA exemption and the 40% top rate but never quantifies the exposure. For a USD 128,205 portfolio, the amount above the exemption is ~USD 68,000; at up to 40% this implies a potential liability of roughly **USD 27,000 (~21% of the portfolio)** — a material, one-off risk that is larger than any single holding. A10 requires the exposure to be "accepted and managed, not ignored," yet the proposal only *documents* Irish-domiciled UCITS as an option and implements no mitigation.
- **File & section:** `investment_proposal.md` §4 (risk 4), §1.2 (A10 row); `assumptions_policy.md` A10.
- **Severity:** **Medium.**
- **Recommended fix:** Quantify the potential estate-tax liability in USD and as a % of the portfolio. Either implement a mitigation (e.g., a UCITS core sleeve) or explicitly record that the client accepts the unmitigated exposure, with the number stated.

### R-07 — Concentration cap check is not look-through; VOO/VTI overlap overstates diversification
- **Issue:** §2.2 verifies the 35% sector cap on a **direct-holding** basis only (QQQ+XLK+AAPL+MSFT+NVDA = 21%). No look-through analysis is performed, so the true technology exposure embedded in VOO (25%) and VTI (15%) is not counted. Separately, §2.3 presents "VOO+VTI = 40%" as a diversification anchor, but VTI fully contains the S&P 500, so the two are ~85% overlapping; the incremental diversification claimed for VTI ("adds US small/mid-cap exposure that the S&P 500 omits," §2) is small relative to its 15% weight. The proposal's concentration-risk mitigation (risk 2) is therefore weaker than presented.
- **File & section:** `investment_proposal.md` §2 (rows 1–2), §2.2, §2.3, §4 (risk 2).
- **Severity:** **Medium.**
- **Recommended fix:** State whether the A8 caps are applied on a direct or look-through basis; if direct, add a look-through estimate of sector exposure. Disclose the VOO/VTI overlap and either reduce VTI or justify it on grounds other than diversification.

### R-08 — Dividend-withholding tax drag is never quantified
- **Issue:** §3.1 and §4 (risk 4) repeatedly reference "the 30% dividend-withholding drag" but no figure is ever computed. Without an assumed portfolio dividend yield, the drag cannot be assessed, and the return estimate (R-04) cannot be verified as net of tax.
- **File & section:** `investment_proposal.md` §3.1, §4 (risk 4); `assumptions_policy.md` A7/A15.
- **Severity:** **Low.**
- **Recommended fix:** State an assumed portfolio dividend yield and compute the annual withholding drag in percentage points, then show it subtracted in the return estimate.

### R-09 — Emergency-fund / liquidity arrangement is only mentioned in passing; A3 is not flagged as an open item
- **Issue:** A3 assumes a 6-month emergency fund held **outside** the portfolio, and this is a precondition for the plan's small cash sleeve. The proposal mentions the emergency fund only inside a single risk-register cell (§4, risk 5) and never states its size, currency or location. §7 lists only A2 and A7 as items requiring client confirmation, omitting A3 — even though, if the emergency fund does not exist, the plan's cash-sleeve logic and equity weight must change (per A3's own "Impact if assumption fails").
- **File & section:** `investment_proposal.md` §4 (risk 5), §7; `assumptions_policy.md` A3.
- **Severity:** **Low.**
- **Recommended fix:** Add a short liquidity/emergency-fund subsection stating the assumed size and location, and add A3 to the §7 confirmation list.

### R-10 — Cash-sleeve purpose is ambiguous and the interim DCA allocation is undisclosed
- **Issue:** §2 describes the 10% SGOV sleeve as "liquidity sleeve and DCA dry powder," while §5.2 says undeployed cash is parked in SGOV during the 6–12 month DCA. It is unclear whether the 10% cash is a **permanent** target weight or is meant to be drawn down after deployment. The proposal also does not disclose the interim (heavily cash-weighted) portfolio profile during the DCA period, which differs materially from the stated 70/20/10 target.
- **File & section:** `investment_proposal.md` §2 (row 12), §5.2.
- **Severity:** **Low.**
- **Recommended fix:** Clarify whether the 10% cash is permanent; if so, remove the "dry powder" framing. Disclose the interim allocation and its risk/return profile during the DCA window.

### R-11 — FX de-peg risk is framed one-sidedly
- **Issue:** §4 (risk 3) treats a de-peg/band change purely as a risk to the unhedged USD exposure. For a HKD-based investor holding USD assets, a HKD de-peg would most plausibly involve HKD **weakening**, which would **increase** the HKD value of the USD portfolio — i.e., the exposure is partly a hedge, not only a risk. The direction of the risk is not analysed.
- **File & section:** `investment_proposal.md` §4 (risk 3), §1.2 (A4/A14 rows).
- **Severity:** **Low.**
- **Recommended fix:** State the direction of the de-peg risk (HKD weakness would benefit a USD-asset holder) and note that the residual risk is a HKD *revaluation*, not a devaluation.

### R-12 — Blended expense ratio (A13 ≤0.20%) is asserted but not computed
- **Issue:** §4 (risk 9) and A13 assert an all-in cost of ≤0.20% p.a., but the proposal never computes the weighted expense ratio. Using the ERs in `research_notes.md` §1, the weighted ER is ~0.06% (VOO 25%×0.03 + VTI 15%×0.03 + QQQ 8%×0.20 + SCHD 7%×0.06 + XLK 5%×0.09 + BND 12%×0.03 + SHY 8%×0.15 + SGOV 10%×0.09), well inside the cap — but the claim is unsubstantiated as written.
- **File & section:** `investment_proposal.md` §4 (risk 9); `assumptions_policy.md` A13.
- **Severity:** **Low.**
- **Recommended fix:** Show the weighted-ER calculation to substantiate the ≤0.20% claim.

---

## 3. Dimension-by-dimension coverage summary

| Dim | Dimension | Verdict | Findings |
|---|---|---|---|
| (a) | Allocation consistent with assumptions | **Partial** — weights/caps consistent, but the plan breaches its own A2 −40% drawdown constraint | R-01, R-02, R-03 |
| (b) | Concentration & single-name caps respected | **Pass on direct basis** — 3% max stock, 25% max ETF, 21% direct tech; but no look-through and VOO/VTI overlap undisclosed | R-07 |
| (c) | FX & tax risk adequately disclosed | **Partial** — FX disclosed (band + tail risk) but de-peg direction one-sided; tax disclosed qualitatively but estate-tax liability unquantified and dividend drag unquantified | R-06, R-08, R-11 |
| (d) | Drawdown & return estimates reasonable / not over-optimistic | **Fail** — drawdown breaches tolerance and is internally inconsistent; return central estimate above the computed blend and net-of-tax basis unclear | R-01, R-02, R-03, R-04, R-05 |
| (e) | Plain-language numbers consistent with main text | **Pass — 0 issues** — every figure in §6 (25 years, ~40%, 3% max single stock, 30% dividends, 6–12 months, 15 assumptions, HKD 1m, four individual companies, four baskets) matches §1–§5 | none |
| (f) | Emergency fund & liquidity arrangements | **Partial** — liquidity sleeve present and emergency fund mentioned, but only in passing; A3 not flagged as an open item; cash-sleeve purpose ambiguous | R-09, R-10 |
| (g) | Data traceability | **Partial** — most figures tagged [UNVERIFIED] with section refs, but the 8–10% equity return input is untraceable and the blended ER is uncomputed | R-05, R-12 |

**Total must-fix items: 12 (R-01 … R-12).** Two are High (R-01, R-02), five Medium (R-03, R-04, R-05, R-06, R-07), five Low (R-08, R-09, R-10, R-11, R-12).

---

## 4. Overall risk opinion

The proposal is well-structured, transparent about its [UNVERIFIED] inputs, and arithmetically correct on weights and amounts. However, it is **not ready for sign-off** because its central risk claim is self-contradictory: the plan is justified by a −40% drawdown tolerance (A2) yet its own estimate reaches −42%, and the drawdown arithmetic does not reconcile with the stated method. The return estimate is also mildly optimistic and its net-of-tax basis is unproven. These are correctable, but R-01 and R-02 must be resolved before the proposal can be presented to the client.

**Recommendation:** Return to the Fund Manager for revision of §3 (drawdown and return estimates) and §4 (tax quantification), then re-review. The plain-language section (§6) requires no change.

---

## 5. Tool-limitation note

- **Tools used:** `shared_read` (1 list + 3 reads) and `file_tool` (1 write). All succeeded on first attempt — **no failures, no retries.**
- **No online verification was performed.** This review is a document-level consistency and methodology audit of the three authoritative files; it does not independently re-verify market statistics, tax thresholds or expense ratios against primary sources. Those remain [UNVERIFIED] as flagged by the upstream research file.
- **Inherited verification gap (disclosed, not introduced here):** the underlying market and tax figures in `research_notes.md` are largely [UNVERIFIED] (its search backend returned only generic Wikipedia hits). This review accepts those figures as given and checks only internal consistency and traceability.

---

*End of risk review. This document is a planning input and does not constitute investment, legal, or tax advice.*
