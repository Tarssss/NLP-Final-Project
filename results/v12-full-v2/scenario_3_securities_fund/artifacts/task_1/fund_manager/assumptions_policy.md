# Assumptions & Investment Policy Register

**Document type:** Assumption register and policy baseline (English deliverable)
**Prepared by:** Fund Manager
**Date of compilation:** 2026 (knowledge cutoff: end of September 2026)
**Upstream input:** `research_notes.md` (Investment Research Analyst) — read in full; all figures below inherit its sourcing convention (**[VERIFIED]** vs. **[UNVERIFIED — see Data Gaps]**).
**Status of this document:** The client has **not** supplied supplementary information. Every assumption below is therefore a **team default assumption (unconfirmed)** unless explicitly marked otherwise. **No item in this register may be labelled "confirmed" until the client answers the confirmation list in §3.**

> **Purpose.** This register fixes the boundary conditions under which the portfolio proposal is built. Every downstream number (target weights, drawdown tolerance, rebalancing rules, tax drag) is only valid inside these assumptions. If an assumption is later found to be false, the "Impact if assumption fails" column states the required adjustment. New assumptions may only be added by registering them here.

---

## 1. Assumption Register

Each entry states: **Assumption value → Basis → Impact if assumption fails.**

### A1 — Investment horizon: 20–30 years (default 25 years)
- **Assumption value:** The capital is long-term money; no planned withdrawal of principal before year 20; the default planning horizon is 25 years.
- **Basis:** Client is described as a 25-year-old individual investor (research_notes.md header). A 20–30 year horizon is the conventional default for a young investor with no stated near-term goal. Long-run US equity annualised return of ~10% p.a. (1926–2023) is only meaningful over multi-decade windows **[UNVERIFIED — research_notes.md §2.1]**.
- **Impact if assumption fails:** If the true horizon is <10 years, the equity weight must be cut materially (a 100% equity portfolio can lose >50% in a severe bear market — research_notes.md §2.1) and the allocation shifted toward short-duration Treasuries/cash (SHY, SGOV, BIL). If the horizon is >30 years, the equity weight could be raised, but only within the A2 drawdown constraint.

### A2 — Risk tolerance: medium-high; can withstand a temporary −40% portfolio drawdown
- **Assumption value:** The client can tolerate a peak-to-trough portfolio decline of up to −40% without forced selling, and will hold through it.
- **Basis:** Default for a young, long-horizon investor. Calibrated against observed index drawdowns: S&P 500 −55% to −57% (GFC 2007–09), −34% (COVID 2020), −25% (2022); Nasdaq-100 −83% (2000–02) **[all UNVERIFIED — research_notes.md §2.1–2.2]**. A −40% portfolio tolerance implies a diversified equity weight below 100% and a meaningful bond/cash sleeve.
- **Impact if assumption fails:** If true tolerance is only −20%, the equity weight must be reduced by roughly half and the bond/cash sleeve increased; if the client cannot actually hold through −40%, the plan must be de-risked *before* the drawdown, not during it. This is the single most important assumption for sizing the portfolio.
- **Revision 2 note (R-01):** This assumption is a **binding constraint** on the allocation. The v1 proposal's stressed drawdown reached −42%, breaching it. The equity sleeve has therefore been capped at **65%** (not ~70%) so the stressed drawdown stays inside −40% (see `investment_proposal.md` §3). If the client confirms a wider tolerance (e.g., −42%), the equity weight may be restored to ~70%, recovering ~0.5pp of expected return.

### A3 — Liquidity needs: no portfolio withdrawals for 20+ years; separate emergency fund of 6 months' expenses held outside this portfolio
- **Assumption value:** This HKD 1,000,000 (~USD 128,000) is investable surplus. Day-to-day liquidity is met by a separate emergency reserve of ~6 months of living expenses, held in HKD cash and **not** counted in this portfolio.
- **Basis:** Standard practice; prevents forced selling of US assets at a loss during a drawdown (which would convert a temporary −40% into a permanent loss). No liquidity requirement was stated by the client.
- **Impact if assumption fails:** If the emergency fund does not exist, the portfolio must hold a larger cash/T-bill sleeve (e.g., SGOV/BIL) and the equity weight must be reduced until the reserve is funded. If the client needs periodic income, a dividend/income tilt (e.g., SCHD) becomes relevant — but note the 30% US dividend withholding drag (A7).

### A4 — Base currency HKD; investment currency USD; no FX hedging
- **Assumption value:** The client's base/reporting currency is HKD; all investments are USD-denominated US-listed securities; no currency hedge is used.
- **Basis:** research_notes.md §3 — the HKD is pegged to the USD within the 7.75–7.85 band (LERS, since May 2005) **[VERIFIED — system description]**, so a HKD-based investor bears minimal day-to-day USD/HKD risk. Hedging a pegged currency would add cost for little benefit.
- **Impact if assumption fails:** If the peg breaks or the band widens (low-probability, high-impact tail risk — research_notes.md §3), unhedged USD exposure becomes a real currency risk and the portfolio would need explicit FX hedging or a shift toward HKD/other-currency assets. If the client's true base currency is not HKD (e.g., they plan to spend in RMB or GBP), the FX analysis must be redone from scratch.

### A5 — No leverage and no options/derivatives
- **Assumption value:** The portfolio uses no margin borrowing, no leveraged/inverse ETFs, and no options or other derivatives. Long-only, cash-funded positions.
- **Basis:** Client is a young individual investor with no stated derivatives experience; leverage amplifies the drawdown in A2 and can force liquidation. Keeps the risk profile consistent with a "hold through −40%" mandate.
- **Impact if assumption fails:** If the client wants leverage or options, the −40% drawdown tolerance (A2) is no longer valid — leveraged exposure can lose >100% of equity. A separate, explicitly risk-budgeted satellite sleeve would be required, and the core policy would remain unlevered.

### A6 — Rebalancing: annual review, with a 5-percentage-point (absolute) band per asset class
- **Assumption value:** The portfolio is reviewed at least annually; a rebalance is triggered when any target asset-class weight drifts more than ±5 percentage points from target. No calendar-only forced rebalancing.
- **Basis:** Band-based rebalancing balances cost control against drift control; annual review suits a long-horizon, low-turnover mandate. Keeps transaction costs and taxable events low (HK has no CGT — A7 — but US-side costs and spreads still apply).
- **Impact if assumption fails:** A tighter band (e.g., ±2pp) raises trading costs and turnover; a wider band (e.g., ±10pp) allows larger unintended risk drift. If the client prefers quarterly rebalancing, costs rise but drift falls — the trade-off must be stated explicitly.

### A7 — Tax status: Hong Kong tax resident, non-US person (NRA); no US–HK tax treaty
- **Assumption value:** The client is a HK tax resident and a non-resident alien (NRA) for US tax purposes. Consequences assumed: (i) 30% US withholding on US-source dividends, with no treaty reduction; (ii) portfolio interest (Treasuries, most US corporate bonds) generally exempt from US withholding; (iii) US generally does not tax NRA capital gains; (iv) HK levies no capital gains tax, no dividend tax, no estate tax.
- **Basis:** research_notes.md §4.1–4.3. Statutory 30% dividend withholding **[VERIFIED — statutory rate]**; no US–HK treaty, portfolio-interest exemption, and HK territorial treatment **[UNVERIFIED — well established]**.
- **Impact if assumption fails:** If the client is in fact a US person (citizen/green-card holder), the entire tax analysis inverts (worldwide US taxation, no 30% NRA withholding, different estate rules) and the proposal must be rebuilt. If a treaty were available, dividend withholding could fall (e.g., to 15%), improving dividend-tilted strategies. If the client is not HK tax resident, HK-side treatment must be re-checked.

### A8 — Single-name and single-instrument caps: max 5% per individual stock; max 25% per single ETF; max 35% per single sector/theme
- **Assumption value:** No individual stock exceeds 5% of the portfolio; no single ETF exceeds 25%; no single sector or theme (e.g., technology/semiconductors) exceeds 35%.
- **Basis:** Controls idiosyncratic single-name risk and concentration risk. research_notes.md §1.2–1.3 flags that sector/thematic funds (QQQ, XLK, SMH) and individual stocks (AAPL, MSFT, NVDA, AMZN) carry higher concentration and single-name risk than broad-market funds (VOO, IVV, VTI).
- **Impact if assumption fails:** If the client wants a concentrated high-conviction position (e.g., >5% in one stock), the portfolio's idiosyncratic risk rises sharply and the −40% drawdown tolerance (A2) may be breached by a single-name event. If caps are set tighter, diversification improves but tracking to a broad benchmark may suffer.

### A9 — Phased entry (dollar-cost averaging) over 6–12 months
- **Assumption value:** The lump sum is deployed in tranches over 6–12 months rather than all at once.
- **Basis:** Reduces regret/sequence risk for a first-time investor and mitigates the risk of entering at a market peak. Trade-off acknowledged: lump-sum investing has historically outperformed DCA on average in rising markets, so DCA is a behavioural-risk control, not a return-maximising choice.
- **Impact if assumption fails:** If the client prefers immediate full deployment, expected return rises slightly but so does the risk of a poor entry point. If the client wants a longer DCA window (>12 months), cash drag increases and the portfolio is under-invested for longer.

### A10 — US estate-tax exposure is accepted and managed, not ignored
- **Assumption value:** The client accepts that US-situs assets (US-domiciled ETFs and US stocks) above the USD 60,000 NRA estate-tax exemption may be exposed to US estate tax at rates up to 40%, and will consider mitigation (e.g., Irish-domiciled UCITS ETFs) as a documented option.
- **Basis:** research_notes.md §4.2 — NRA estate-tax exemption of only USD 60,000 vs. ~USD 13.6m for US persons; rates to 40% **[UNVERIFIED — thresholds change with legislation]**. For a ~USD 128,000 portfolio this is a material, often-overlooked risk.
- **Impact if assumption fails:** If the client is unwilling to accept this exposure, the portfolio should shift toward non-US-situs vehicles (Irish-domiciled UCITS), which are outside the stated "US-listed" universe and may carry different broker access/costs. If the exemption is legislated higher, the exposure shrinks. This assumption must be re-verified against current IRS figures before any decision.
- **Revision 2 note (R-06):** The exposure is now **quantified** in `investment_proposal.md` §4 (risk 4): for a USD 128,205 portfolio, ~USD 68,000 sits above the USD 60,000 exemption; at the 40% top rate this implies a potential one-off liability of **~USD 27,000 (~21% of the portfolio)**. To satisfy the "managed, not ignored" requirement, the proposal now recommends either (a) holding the core in Irish-domiciled UCITS ETFs, or (b) an explicit client acceptance of the unmitigated ~USD 27,000 exposure. This is an open item in the proposal's §7.

### A11 — Broker and custody: a low-cost international broker (e.g., IBKR-type) with W-8BEN on file
- **Assumption value:** Execution and custody via a broker offering US-listed securities, low commissions, competitive FX conversion, and fractional-share support; Form W-8BEN filed to certify non-US status.
- **Basis:** research_notes.md §5.1–5.2 — US online brokers offer USD 0 commission; IBKR is widely used by HK/international investors; W-8BEN is required to certify non-resident status (it does not reduce the 30% rate absent a treaty) **[UNVERIFIED]**.
- **Impact if assumption fails:** A higher-cost HK bank/broker raises commissions, custody and FX spreads, directly reducing net return. If fractional shares are unavailable, small positions (e.g., a 5% cap on a high-priced stock) may be hard to implement precisely, and minimum trade units (1 share) apply.

### A12 — Return objective and benchmark: long-run target ~7–8% p.a. nominal in USD, benchmarked to a global/US equity-heavy composite
- **Assumption value:** The portfolio targets a long-run nominal USD return of roughly 7–8% p.a. (net of the assumed cost/tax drag), measured against a composite benchmark (e.g., ~70–80% broad US equity / ~20–30% bonds & cash).
- **Basis:** Derived from long-run S&P 500 ~10% p.a. nominal **[UNVERIFIED — research_notes.md §2.1]** less a haircut for the bond/cash sleeve, the 30% dividend-withholding drag (A7), and costs. This is a **forward-looking judgment**, not a historical fact, and is stated as such.
- **Impact if assumption fails:** If realised returns are structurally lower (e.g., a prolonged low-return regime), the client may need to save more or extend the horizon. If the client's true objective is capital preservation rather than growth, the equity weight must fall and the target return must be cut.
- **Acceptance-review note (A-01):** The default target of 7–8% p.a. is **not achievable at the 65% equity weight**; the achievable central return is ~6.5%. The proposal's §1.1 objective has been restated to ~6.5% accordingly. The 7–8% figure is retained here only as the client's *aspiration*, not as the plan's expected outcome.
- **Revision 2 note (R-04):** The 7–8% target is **not met** by the revised (65/25/10) allocation. The recomputed **net** central estimate is **~6.5%** (gross blend ~5.7–7.8%, less ~0.3pp dividend-withholding drag and ~0.06pp cost). The gap is the direct cost of respecting the A2 −40% drawdown constraint. The client must choose between the lower return with the −40% tolerance intact, or a wider tolerance (~−42%) that restores a 70% equity weight and ~7.0%. See `investment_proposal.md` §3.1 and §7.

### A13 — Inflation and cost assumptions: long-run USD inflation ~2–3% p.a.; all-in portfolio cost ≤0.20% p.a.
- **Assumption value:** Planning assumes ~2–3% p.a. long-run USD inflation and an all-in portfolio expense ratio of ≤0.20% p.a. (weighted average of low-cost ETFs).
- **Basis:** Broad-market ETFs (VOO/IVV/VTI at ~0.03% ER) and bond ETFs (BND/AGG at ~0.03%) support a low blended cost **[ER figures UNVERIFIED — research_notes.md §1, §6]**. Inflation is a standard long-run planning input.
- **Impact if assumption fails:** Higher inflation erodes real returns and argues for more equity/growth exposure; higher realised costs (e.g., active or thematic funds at 0.20–0.35% ER) directly reduce net return and should be justified by expected excess return.
- **Revision 2 note (R-12):** The ≤0.20% cost claim is now **substantiated** by an explicit weighted-ER calculation in `investment_proposal.md` §4 (risk 9): VOO 25%×0.03 + VTI 15%×0.03 + QQQ 5%×0.20 + SCHD 7%×0.06 + XLK 3%×0.09 + BND 17%×0.03 + SHY 8%×0.15 + SGOV 10%×0.09 = **~0.06% p.a.**, well inside the cap.

### A14 — Currency regime: the LERS 7.75–7.85 band holds; no de-peg during the horizon
- **Assumption value:** The HKD–USD peg continues to operate within the 7.75–7.85 band; no de-peg or band change occurs.
- **Basis:** research_notes.md §3 — LERS in force since May 2005, HKMA intervention via the Aggregate Balance and Convertibility Undertakings **[VERIFIED — system description]**.
- **Impact if assumption fails:** A de-peg/band change is a low-probability, high-impact tail risk. If it occurs, the unhedged USD exposure (A4) becomes a genuine currency risk and the portfolio would need FX hedging or a reallocation toward HKD/other-currency assets. This is a tail-risk assumption, not a base-case certainty.

### A15 — No US–HK tax treaty: full 30% dividend withholding is the base case
- **Assumption value:** The 30% US dividend withholding applies in full to all US-source dividends (ETFs and individual stocks); no treaty relief is assumed.
- **Basis:** research_notes.md §4.1 — Hong Kong has no US income-tax treaty **[UNVERIFIED — well established]**; statutory rate 30% **[VERIFIED — statutory rate]**.
- **Impact if assumption fails:** If a treaty were available, dividend withholding could fall (e.g., to 15%), materially improving dividend-tilted strategies (SCHD, high-dividend stocks). Conversely, if the client's residency changes to a treaty country, the tax drag changes and the strategy should be revisited.

### A16 — Equity return input: forward-looking haircut to 8–10% p.a. (vs. ~10% historical) — NEW in v2
- **Assumption value:** The long-run expected return used for the equity sleeve in the return estimate is **8–10% p.a. nominal USD**, a deliberate haircut below the historical figure.
- **Basis:** `research_notes.md` §2.1 records ~10% p.a. (1926–2023) and ~13% p.a. (2015–2024) **[UNVERIFIED]**. The v1 proposal used an 8–10% input that was traceable to neither the research file nor this register (risk review R-05). Registering it here makes the input traceable and makes the forward-looking conservatism explicit. The haircut reflects the widely-held view that forward returns may be structurally lower than history (see A12).
- **Impact if assumption fails:** If the true forward equity return is the full ~10% historical figure, the portfolio's expected return rises by ~0.5–1.0pp and the A12 7–8% target becomes achievable at the 65% equity weight. If forward returns are lower still (e.g., 6–7%), the central estimate falls below 6% and the client may need to save more or extend the horizon. This is a **forward-looking judgment**, not a historical fact.

---

## 2. Numerical Consistency Note

This register contains **no asset weights** — it is a policy/assumption document, not the allocation. The allocation proposal (a separate deliverable) must satisfy the hard check that all asset-class weights sum to **100% (±0.5% tolerance)**. The caps in A8 (5% single stock / 25% single ETF / 35% single sector) are binding constraints on that allocation and must be verified against it before sign-off.

---

## 3. Assumptions Requiring Client Confirmation (Open Items)

The following assumptions are **team defaults (unconfirmed)** and must be confirmed or corrected by the client. Until answered, they remain labelled **assumption (unconfirmed)** and must not be treated as agreed.

| # | Assumption | Why it needs confirmation | Default if no answer |
|---|---|---|---|
| A1 | 20–30 year horizon (default 25y) | Determines equity/bond split | 25 years |
| A2 | Can tolerate −40% drawdown | Single most important sizing input | −40% |
| A3 | Emergency fund exists outside portfolio | Prevents forced selling | 6 months' expenses assumed to exist |
| A4 | Base currency HKD, no FX hedge | Drives currency risk analysis | HKD base, unhedged |
| A5 | No leverage / no options | Defines risk profile | No leverage, no options |
| A6 | Annual review, ±5pp rebalance band | Affects turnover and cost | Annual, ±5pp |
| A7 | HK tax resident, non-US person (NRA) | Inverts the entire tax analysis if wrong | HK resident NRA |
| A8 | 5% stock / 25% ETF / 35% sector caps | Concentration-risk control | As stated |
| A9 | Phased entry over 6–12 months | Entry-timing risk | 6–12 months DCA |
| A10 | Accepts US estate-tax exposure (USD 60k threshold) | Material, often-overlooked risk | Accepted, mitigation optional |
| A11 | Low-cost international broker + W-8BEN | Cost and access | IBKR-type assumed |
| A12 | Target ~7–8% p.a. nominal USD (aspiration; achievable ~6.5% at 65% equity — see A-01 note) | Return expectation | 7–8% p.a. aspiration |
| A13 | Inflation 2–3%; cost ≤0.20% p.a. | Real-return and cost planning | As stated |
| A14 | LERS band holds (no de-peg) | Tail-risk assumption | Band holds |
| A15 | No US–HK treaty → full 30% withholding | Tax drag on dividends | 30% applies |
| A16 | Equity return input haircut to 8–10% (vs. ~10% historical) | Makes the return input traceable (R-05) | 8–10% p.a. |

**Sign-off statement:** This deliverable is based on **0 client-confirmed assumptions + 16 team default assumptions**. It must not be represented as client-approved until the items above are answered.

**Revision 2 note:** A2, A10, A12 and A13 were amended and A16 was added in response to `risk_review.md` (R-01, R-06, R-04, R-12, R-05 respectively). A3 was already present but is now explicitly flagged as an open item in the proposal's §7 (R-09).

**Acceptance-review note (A-01):** In response to `acceptance_review.md`, A12 was further annotated to record that the 7–8% default target is **not achievable at the 65% equity weight** (achievable central return ~6.5%), and the proposal's §1.1 objective was restated to ~6.5% accordingly. The 7–8% figure is retained only as the client's aspiration. No other assumption in this register was affected by the acceptance review.

---

*End of assumptions & policy register. This document is a planning input and does not constitute investment, legal, or tax advice. All tax and market figures inherit the [VERIFIED]/[UNVERIFIED] tagging of `research_notes.md` and must be re-verified against primary sources (IRS, HKMA, issuer fund pages) before any investment decision.*
