# Investment Proposal (v2.1) — US-Listed Portfolio for a Hong Kong Individual Investor

**Document type:** Investment proposal (single authoritative version of the plan) — **Revision 2.1**
**Prepared by:** Fund Manager
**Revision 2.1 basis:** Revised in response to the independent acceptance review `acceptance_review.md` (Risk Manager, sha256 `265618f0a077…`), which raised 5 must-fix items (A-01…A-05). A-01…A-04 are fixed in this document; A-05 concerns `client_intro.md` (owned by Marketing) and is handed off for T9. See the **Acceptance-review fixes** table in §8.1.
**Date of compilation:** 2026 (knowledge cutoff: end of September 2026)
**Revision 2 basis:** Revised in response to the independent risk review `risk_review.md` (Risk Manager, sha256 `41a2d7c54401…`), which raised 12 must-fix items (R-01…R-12). Every item is dispositioned in the **Revision Log** at the end of this document. The review's numerical check confirmed the v1 arithmetic was correct; the changes below are to methodology, disclosure and assumption-consistency.
**Upstream inputs (read in full, not summaries):**
- `research_notes.md` (Investment Research Analyst) — sha256 `f82fcf8bdf8b…`
- `assumptions_policy.md` (Fund Manager) — sha256 `ef477caddaa1…` (v1); revised in parallel to v2
- `risk_review.md` (Risk Manager) — sha256 `41a2d7c54401…`

**Sourcing convention inherited from `research_notes.md`:** every material figure is tagged **[VERIFIED]** (confirmed against a retrieved source) or **[UNVERIFIED — see Data Gaps]**. All market statistics and tax thresholds below are **[UNVERIFIED]** unless stated, and must be re-checked against primary sources (issuer fund pages, IRS, HKMA) before any decision.

> **Status / honesty note.** The client has supplied **no** supplementary information. This proposal is therefore built entirely on the **16 team default assumptions (A1–A16, all unconfirmed)** registered in `assumptions_policy.md`. It is **not** client-approved. It is a planning document, not investment, legal, or tax advice.

---

## 1. Investment Objective and Key Assumptions Summary

### 1.1 Objective
To grow a HKD 1,000,000 (~USD 128,205 at the 7.80 linked-rate midpoint) lump sum over a **20–30 year horizon (default 25 years)** into a diversified, low-cost, long-only portfolio of US-listed securities, targeting a **long-run nominal USD return of ~6.5% p.a.** — the level achievable under the binding A2 −40% drawdown constraint, and explicitly **below the 7–8% p.a. aspiration recorded in A12** — while keeping the worst-case portfolio drawdown within the client's stated tolerance of **−40%** (A2).

> **Revision 2 note (R-01).** In v1 the estimated worst-case drawdown reached −42%, which **breached** the plan's own binding A2 −40% tolerance. The equity sleeve has therefore been reduced from 70% to **65%** so that the stressed drawdown stays inside −40% (see §3). The consequence is a lower expected return (central ~6.5%, below the A12 7–8% target); this trade-off is stated explicitly in §3.1 and is an open item for the client.

### 1.2 Key assumptions this plan depends on (from `assumptions_policy.md`)
| Ref | Assumption (all unconfirmed team defaults) | Effect on this plan |
|---|---|---|
| A1 | Horizon 20–30y (default 25y) | Justifies a growth-tilted equity weight |
| A2 | Can hold through a −40% drawdown | Caps equity at **65%** (revised from ~70%; see §3) |
| A3 | Emergency fund (6 months) held outside this portfolio | Allows a small cash sleeve (10%) rather than a large one |
| A4 | Base currency HKD; assets USD; no FX hedge | USD/HKD risk is minimal inside the LERS band |
| A5 | No leverage, no options/derivatives | Long-only, cash-funded positions only |
| A6 | Annual review; ±5pp rebalance band | Low turnover, low cost |
| A7 | HK tax resident, non-US person (NRA) | 30% dividend withholding; interest exempt; no HK CGT |
| A8 | Caps: 5% single stock / 25% single ETF / 35% single sector | Binding constraints on §2 (all satisfied on a direct basis; look-through disclosed in §2.2) |
| A9 | Phased entry over 6–12 months | DCA schedule in §5 |
| A10 | US estate-tax exposure accepted (USD 60k NRA threshold) | Quantified in §4 (risk 4): ~USD 27,000 (~21% of portfolio) |
| A11 | Low-cost international broker + W-8BEN | Cost assumption ≤0.20% p.a. |
| A12 | Target ~7–8% p.a. nominal USD | Return estimate in §3 — **the 7–8% default target is NOT met at the 65% equity weight; the achievable central return is ~6.5% (see §3.1). The §1.1 objective is therefore stated at the achievable ~6.5%, not at the aspiration.** |
| A13 | Inflation 2–3%; all-in cost ≤0.20% p.a. | Real-return framing; weighted ER computed in §4 (risk 9) |
| A14 | LERS 7.75–7.85 band holds (no de-peg) | Tail risk only |
| A15 | No US–HK treaty → full 30% withholding | Tax drag on dividend-tilted holdings |
| A16 | Equity return input haircut to 8–10% (vs. ~10% historical) | **New in v2 (R-05)** — makes the return input traceable |

**Sign-off basis:** 0 client-confirmed assumptions + 16 team default assumptions.

---

## 2. Asset Allocation

**Total investable: HKD 1,000,000 = USD 128,205 (at 7.80 HKD/USD).** All weights are target weights. Amounts are rounded to the nearest HKD 1,000 / USD 1.

| # | Ticker | Name | Class | Target wt % | Amount (HKD) | Amount (USD) | Rationale |
|---|---|---|---|---|---|---|---|
| 1 | VOO | Vanguard S&P 500 ETF | US broad-market equity | 25.0% | 250,000 | 32,051 | Core US large-cap holding at the lowest cost tier (ER ~0.03%) **[UNVERIFIED]**; the single largest, most diversified building block. Held at the A8 25% single-ETF cap. |
| 2 | VTI | Vanguard Total Stock Market ETF | US broad-market equity | 15.0% | 150,000 | 19,231 | Adds US small/mid-cap exposure that the S&P 500 omits, at the same ~0.03% ER **[UNVERIFIED]**. Note: VTI ~85% overlaps VOO (see §2.2); it is retained for the small/mid-cap tail, not for broad diversification. |
| 3 | QQQ | Invesco QQQ Trust (Nasdaq-100) | Large-cap growth / tech proxy | 5.0% | 50,000 | 6,410 | Deliberate but modest growth tilt for a 25-year horizon; used as a technology proxy per research_notes.md §1.2. **Reduced from 8% to 5% in v2 (R-01/R-07)** to lower equity and look-through technology exposure. |
| 4 | SCHD | Schwab US Dividend Equity ETF | US dividend equity | 7.0% | 70,000 | 8,974 | Quality/dividend factor tilt and a partial offset to the tech-heavy growth sleeve. Note the 30% US dividend withholding drag (A7/A15) reduces its after-tax appeal. |
| 5 | XLK | Technology Select Sector SPDR | Sector / thematic equity | 3.0% | 30,000 | 3,846 | Targeted technology exposure at lower cost than SMH. **Reduced from 5% to 3% in v2 (R-01/R-07)** to respect the 35% sector cap on a look-through basis. |
| 6 | AAPL | Apple Inc. | Individual stock | 3.0% | 30,000 | 3,846 | High-quality mega-cap; within the 5% single-stock cap (A8). Idiosyncratic single-name risk acknowledged. |
| 7 | MSFT | Microsoft Corp. | Individual stock | 3.0% | 30,000 | 3,846 | Diversified software/cloud franchise; within the 5% cap. |
| 8 | NVDA | NVIDIA Corp. | Individual stock | 2.0% | 20,000 | 2,564 | Semiconductor/AI exposure; sized at 2% because of high single-name volatility. |
| 9 | AMZN | Amazon.com Inc. | Individual stock | 2.0% | 20,000 | 2,564 | Consumer-discretionary/cloud exposure that is *not* classified as technology, aiding sector diversification. |
| 10 | BND | Vanguard Total Bond Market ETF | US investment-grade bonds | 17.0% | 170,000 | 21,795 | Core bond ballast to damp portfolio volatility and drawdown; ~0.03% ER **[UNVERIFIED]**. **Increased from 12% to 17% in v2 (R-01)** to fund the equity reduction. |
| 11 | SHY | iShares 1–3 Year Treasury Bond ETF | Short-duration Treasuries | 8.0% | 80,000 | 10,256 | Low interest-rate sensitivity; Treasury interest is generally exempt from US withholding for NRAs (A7), making it tax-efficient. |
| 12 | SGOV | iShares 0–3 Month Treasury Bond ETF | Cash equivalent | 10.0% | 100,000 | 12,821 | **Permanent** liquidity sleeve (10% target weight — see §5.2 for the DCA mechanics); T-bill interest generally withholding-exempt (A7). |
| | | **TOTAL** | | **100.0%** | **1,000,000** | **128,205** | |

### 2.1 Numerical consistency check (hard check)
- Sum of weights: 25.0 + 15.0 + 5.0 + 7.0 + 3.0 + 3.0 + 3.0 + 2.0 + 2.0 + 17.0 + 8.0 + 10.0 = **100.0%** ✅ (within ±0.5% tolerance)
- Sum of HKD amounts: 250,000 + 150,000 + 50,000 + 70,000 + 30,000 + 30,000 + 30,000 + 20,000 + 20,000 + 170,000 + 80,000 + 100,000 = **HKD 1,000,000** ✅
- Sum of USD amounts: 32,051 + 19,231 + 6,410 + 8,974 + 3,846 + 3,846 + 3,846 + 2,564 + 2,564 + 21,795 + 10,256 + 12,821 = **USD 128,204** (≈128,205; rounding only) ✅

### 2.2 Constraint check against A8 caps (direct basis, with look-through disclosure — R-07)
The A8 caps are applied on a **direct-holding basis** (the standard, verifiable convention). A look-through estimate is disclosed below so the reader can see the true embedded exposure.

| Cap (A8) | Limit | Largest holding (direct) | Pass? |
|---|---|---|---|
| Single individual stock | ≤5% | AAPL / MSFT at 3.0% | ✅ |
| Single ETF | ≤25% | VOO at 25.0% (at cap) | ✅ |
| Single sector/theme (technology), direct | ≤35% | QQQ 5 + XLK 3 + AAPL 3 + MSFT 3 + NVDA 2 = **16.0%** | ✅ |

**Look-through technology estimate (approximate, [UNVERIFIED]):** broad-market funds embed substantial technology. Using rough index weights (VOO ~32% tech, VTI ~30% tech, QQQ ~50% tech, XLK 100%, AMZN ~0% as consumer-discretionary — see the classification note below):
- VOO 25% × 32% = 8.0%; VTI 15% × 30% = 4.5%; QQQ 5% × 50% = 2.5%; XLK 3% × 100% = 3.0%; AAPL 3.0%; MSFT 3.0%; NVDA 2.0%; AMZN 0% → **look-through technology ≈ 26%**, still inside the 35% cap but materially higher than the 16% direct figure. The v2 reduction of QQQ and XLK lowers this from ~30% (v1) to ~26%.

**AMZN classification note (A-04):** AMZN is treated as **0% technology** on a standard sector-classification basis (`research_notes.md` §1.3 classifies it "Consumer Discretionary / Cloud"). This is a **judgment, not a fact**: AWS is a major cloud/technology business, so if a portion of AMZN were counted as technology, look-through technology would rise by up to ~2pp (to ~28%) — still inside the 35% cap. The 0% treatment is retained for consistency with the index sector convention, and the sensitivity is disclosed here so the reader can see the true embedded exposure.

**VOO/VTI overlap disclosure (R-07):** VTI fully contains the S&P 500, so VOO and VTI are ~85% overlapping. The combined 40% (VOO 25% + VTI 15%) is therefore **not** 40% of independent diversification; the incremental benefit of VTI is limited to the small/mid-cap tail (~15% of VTI's own holdings). VTI is retained on that narrow ground, not as a broad diversifier.

### 2.3 Class-level summary
| Class | Weight |
|---|---|
| US equity (broad + growth + dividend + sector + single names) | 65.0% |
| Fixed income (BND + SHY) | 25.0% |
| Cash equivalents (SGOV) | 10.0% |
| **Total** | **100.0%** |

---

## 3. Expected Return, Volatility and Maximum Drawdown — Estimates, Method and Limitations

> **These are forward-looking estimates, not historical facts and not guarantees.** They are derived by combining the historical statistics in `research_notes.md` §2 (all **[UNVERIFIED]**) with the assumption register. Past performance does not predict future results.

### 3.1 Estimates
| Metric | Estimated range (nominal USD, p.a.) | Basis |
|---|---|---|
| Expected annualised return (**net** of tax and cost) | **~5.3% to 7.4%** (central ~6.4%, stated as ~6.5%) | Gross weighted blend: equity 65% × 8–10% (A16) = 5.2–6.5%; bonds 25% × 2–3% **[UNVERIFIED, §2.3]** = 0.5–0.75%; cash 10% × 0–5% **[UNVERIFIED, §2.5]** = 0–0.5% → **gross 5.7–7.8%**. Less dividend-withholding drag ~0.3pp (R-08) and cost ~0.06pp (R-12) → **net ~5.3–7.4%, central ~6.4%** (the computed range is presented as-is; the earlier "~5.5–7.5%" rounding is superseded — see the rounding note below). |
| Expected annualised volatility | **~11% to 14%** | Weighted blend: equity vol ~15–18% **[UNVERIFIED, §2.1]** × 65% + bond vol ~5–6% **[UNVERIFIED, §2.3]** × 25% + cash ~0.5% × 10% ≈ 12%, with a qualitative allowance for imperfect correlation. |
| Estimated maximum drawdown (severe bear) | **~−34.5% to −39.5%** | Two explicit stress scenarios (see §3.2). **Within the A2 −40% tolerance.** |

> **Rounding note (A-02).** The computed net range is **5.34–7.39%**; it is now presented as **5.3–7.4%** (one decimal, half-up). The v2 draft's "~5.5–7.5%" rounded the lower bound up by ~0.16pp and is superseded. The central estimate is ~6.4% (midpoint of the computed range), stated as ~6.5% for readability.

> **Return-vs-risk trade-off (R-01/R-04, stated honestly).** The central net return of ~6.5% is **below the A12 target of 7–8%**. The gap is the direct cost of respecting the A2 −40% drawdown constraint: at 70% equity the central return would be ~7.0% but the stressed drawdown would reach ~−41.5% (breaching A2). The client must choose one of: (i) accept the lower ~6.5% central return with the −40% tolerance intact (this proposal's default); or (ii) raise the confirmed tolerance to ~−42% and restore a 70% equity weight, recovering ~7.0%. This is an open item in §7.

### 3.2 Method (explicit arithmetic — R-02, R-03)
1. **Weighted-average return:** each asset class's expected return is multiplied by its target weight and summed (arithmetic shown in §3.1). The figure is stated **net** of the quantified tax and cost drags.
2. **Volatility:** a weighted blend of class volatilities with a qualitative correlation allowance (a full covariance matrix was **not** computed — see limitations).
3. **Drawdown:** a deterministic stress test, now shown term-by-term so the result reconciles with the reported range:
   - **Scenario 1 — equity-led bear, bonds cushion:** equity −55% × 65% = **−35.75%**; bonds +5% × 25% = **+1.25%**; cash 0% → **total ≈ −34.5%**.
   - **Scenario 2 — 2022-style joint decline (R-03):** equity −55% × 65% = **−35.75%**; bonds −15% × 25% = **−3.75%**; cash 0% → **total ≈ −39.5%**.
   - The reported range (−34.5% to −39.5%) is the span of these two scenarios. Scenario 2 is the binding case and remains inside −40%. **Disclosure:** a single-scenario estimate that assumes bonds always cushion would understate tail risk; the joint-decline scenario is included precisely because `research_notes.md` §2.3 records an AGG-type index drawdown of ~−18% in 2021–22.

### 3.3 Limitations (explicit)
- **No covariance matrix / no Monte-Carlo.** Correlations between holdings are treated qualitatively; true portfolio volatility could differ.
- **All inputs are [UNVERIFIED].** The underlying return/vol/drawdown figures come from general market knowledge, not a retrieved primary dataset (`research_notes.md` §6, items 1–2).
- **Two-point stress, not a distribution.** The drawdown figures are two scenarios, not probabilities; a worse joint decline than Scenario 2 is possible.
- **Tax and cost drags are approximations.** The 30% dividend withholding applies only to the dividend-paying portion; the exact drag depends on realised yields (assumed portfolio yield ~1.0% — see §4, risk 4).
- **Forward returns may be structurally lower** than history (A12/A16 sensitivity).

---

## 4. Risk Register and Mitigation

| # | Risk | Description | Mitigation |
|---|---|---|---|
| 1 | **Market / systematic risk** | A broad equity bear market can cut the portfolio by ~34.5–39.5% (see §3). | Long 25-year horizon (A1); 35% in bonds/cash; DCA entry (A9); pre-commitment to hold through the drawdown (A2). Equity capped at 65% so the stressed drawdown stays inside −40%. |
| 2 | **Concentration risk** | Direct technology/tech-adjacent holdings total 16%; on a look-through basis technology is ~26% (see §2.2). Single names and single ETFs could dominate. | A8 caps enforced (5% stock / 25% ETF / 35% sector, direct basis); broad-market core (VOO+VTI = 40%, but ~85% overlapping — disclosed); AMZN and SCHD add non-tech exposure; QQQ/XLK reduced in v2. |
| 3 | **Currency / FX risk** | USD assets held by a HKD-based investor. | Minimal inside the LERS 7.75–7.85 band **[VERIFIED — system description, §3]**; residual band-edge risk ≤~1.3%. **Direction of tail risk (R-11):** a de-peg/band change (A14) would most plausibly involve HKD **weakening**, which would **increase** the HKD value of the USD portfolio — i.e., the unhedged USD exposure is partly a *hedge*, not only a risk. The genuine residual risk is a HKD **revaluation** (HKD strengthening), which would reduce the HKD value; mitigation would be FX hedging or reallocation to HKD assets. |
| 4 | **Tax risk** | 30% US dividend withholding (no US–HK treaty, A15) drags dividend-tilted holdings; US estate tax on US-situs assets above the USD 60,000 NRA exemption at rates to 40% (A10). | **Dividend drag quantified (R-08):** assumed portfolio dividend yield ~1.0% (equity sleeve 65% × ~1.5% yield) × 30% withholding = **~0.3pp p.a.**, subtracted in §3.1. **Estate-tax exposure quantified (R-06):** portfolio USD 128,205 − USD 60,000 exemption = ~USD 68,000 exposed; at the 40% top rate this implies a potential one-off liability of **~USD 27,000 (~21% of the portfolio)** — larger than any single holding. **Mitigation:** favour withholding-exempt Treasuries (SHY, SGOV) and low-dividend growth; keep the dividend tilt modest (SCHD 7%); and, to address the estate exposure, either (a) hold the core in Irish-domiciled UCITS ETFs (outside the stated US-listed universe; different broker access/costs), or (b) explicitly record that the client accepts the unmitigated ~USD 27,000 exposure. **All thresholds [UNVERIFIED] — re-verify with IRS.** |
| 5 | **Liquidity risk** | Need to sell at a bad time, or inability to exit a position. | 10% cash sleeve (SGOV) + 8% short Treasuries (SHY) are highly liquid; a separate 6-month emergency fund held **outside** the portfolio in HKD cash (A3 — see §5.4) prevents forced selling; all holdings are large, liquid ETFs/mega-caps. |
| 6 | **Behavioural risk** | Panic-selling during a drawdown converts a temporary loss into a permanent one; regret after a lump-sum entry. | Phased 6–12 month DCA (A9); written −40% pre-commitment (A2); annual review discipline (A6) rather than reactive trading. |
| 7 | **Interest-rate / duration risk** | Bond sleeve loses value if rates rise (AGG-type index fell ~−18% in 2021–22 **[UNVERIFIED, §2.3]**). | Split duration: BND (intermediate) + SHY (1–3y) + SGOV (0–3m); no long-duration TLT. This risk is now **fed into the stress test** as Scenario 2 (§3.2), which assumes bonds fall −15% alongside equities. |
| 8 | **Inflation / real-return risk** | Inflation of 2–3% p.a. (A13) erodes real returns. | 65% equity growth sleeve is the primary inflation hedge over 25 years. |
| 9 | **Cost / implementation risk** | Commissions, FX spreads, custody fees erode returns. | Low-cost ETFs; **weighted expense ratio computed (R-12):** VOO 25%×0.03 + VTI 15%×0.03 + QQQ 5%×0.20 + SCHD 7%×0.06 + XLK 3%×0.09 + BND 17%×0.03 + SHY 8%×0.15 + SGOV 10%×0.09 = **~0.06% p.a.**, well inside the A13 ≤0.20% cap. Low-cost international broker (A11); annual (not frequent) rebalancing (A6). |
| 10 | **Regime / policy risk** | Changes to US tax law, the LERS, or broker access. | Documented as tail risks (A10, A14); annual review to re-assess; no leverage means no forced liquidation. |

---

## 5. Rebalancing Rules and Execution Steps

### 5.1 Rebalancing policy (A6)
- **Review frequency:** at least **annually**.
- **Trigger:** rebalance when any asset-class weight drifts **more than ±5 percentage points** from its target. No calendar-only forced rebalancing.
- **Method:** rebalance back to target weights using cash flows first (dividends, new contributions) before selling; prefer selling overweight positions and buying underweight ones to minimise turnover.
- **Cost awareness:** HK has no capital-gains tax (A7), so rebalancing is not tax-expensive on the HK side; US-side spreads and any regulatory fees still apply. A tighter band (±2pp) raises cost; a wider band (±10pp) allows larger risk drift — the ±5pp default balances the two.

### 5.2 Phased entry (DCA) schedule (A9) and interim allocation (R-10)
Deploy the lump sum in **equal monthly tranches over 6–12 months** (default: 12 monthly tranches of ~HKD 83,333 each) into the target weights, holding undeployed cash in SGOV.
- **The 10% SGOV sleeve is a permanent target weight**, not "dry powder" to be spent down. During the DCA window, *undeployed* cash sits in SGOV **on top of** the permanent 10% sleeve, so the interim portfolio is temporarily cash-heavy.
- **Interim allocation disclosure (R-10):** at the start of the DCA the portfolio is ~100% cash; at the midpoint of a 12-month schedule it is roughly half cash. The interim portfolio therefore has a **lower expected return and a lower drawdown risk** than the fully-invested 65/25/10 target. The target profile in §2–§3 applies only once deployment is complete.
- **Rationale:** reduces sequence/regret risk for a first-time investor and avoids a single bad entry point.
- **Trade-off (stated honestly):** lump-sum investing has historically outperformed DCA on average in rising markets; DCA is a **behavioural-risk control, not a return-maximising choice** (A9).

### 5.3 Execution steps
1. Open/confirm a low-cost international brokerage account; file **Form W-8BEN** to certify non-US (NRA) status (A11).
2. Convert HKD to USD in tranches to manage FX spread; note the LERS band means FX timing matters little (A4).
3. Place the first tranche across the 12 target holdings in the §2 proportions; park undeployed cash in SGOV.
4. Repeat monthly until fully invested (6–12 months).
5. Set a calendar reminder for the annual review; check the ±5pp band and rebalance if breached.
6. Re-verify all **[UNVERIFIED]** figures (ERs, tax thresholds, yields) at each annual review.

### 5.4 Liquidity and emergency-fund arrangement (R-09)
- **Assumed arrangement (A3, unconfirmed):** a separate emergency reserve equal to **~6 months of living expenses**, held in **HKD cash**, **outside** this portfolio and not counted in the HKD 1,000,000.
- **Why it matters:** this reserve is the precondition for the plan's small 10% cash sleeve. If it does not exist, the portfolio itself must hold a larger cash/T-bill sleeve and the equity weight must be reduced until the reserve is funded (per A3's "Impact if assumption fails").
- **Status:** A3 is an **open item** requiring client confirmation (added to §7 in v2).

---

## 6. Plain-Language Summary (internal summary — the authoritative client version is `client_intro.md`)

> **A-03 note (single client-facing source).** The task designates `client_intro.md` (Marketing) as the **sole authoritative client-facing document**. This §6 is retained only as an **internal plain-language summary** of the plan and is **not** the client deliverable. If the two ever diverge, `client_intro.md` governs. Any change to the plan's numbers must be propagated to `client_intro.md` by its owner (Marketing).

*This section is a faithful re-telling of the plan above in everyday language. It adds no new advice and changes no numbers.*

**The short version.** You have about one million Hong Kong dollars to invest for the very long term — roughly 25 years. The plan puts most of your money into a wide spread of American companies, a smaller part into safe US government and corporate loans, and keeps a little in cash. The goal is to grow your money over decades, not to get rich next year.

**Why so much in shares?** Think of a share as owning a tiny slice of a business. Over 25 years, businesses as a group have historically grown faster than savings accounts. But the price of that growth is a bumpy ride: in bad years the whole market can fall by more than half. We are deliberately not putting everything in shares, because you told us (well, we assumed) you could stomach a drop of about 40% without panicking and selling. Selling in a panic is the one thing that turns a temporary paper loss into a real, permanent one. We have sized the share portion so that even a very bad market should not lose you more than about 40%.

**What exactly are we buying?** Mostly "baskets" — funds that hold hundreds of companies at once, so no single company can sink you. The biggest basket simply tracks the 500 largest US companies. A second basket adds smaller companies. A third leans toward fast-growing technology firms. A fourth holds steady dividend-paying companies, and a fifth is a small, focused technology basket. On top of the baskets we hold four well-known individual companies (Apple, Microsoft, Nvidia, Amazon), but each is kept small — no more than 3% of your money — so a single company's bad news can't hurt much. The rest is in bonds (loans that pay interest) and short-term government IOUs that act like a safe parking spot for cash.

**Why not just buy one thing?** Because spreading your money around — "diversification" — is the closest thing to a free lunch in investing. If one basket stumbles, others may hold up. (One honest caveat: two of our biggest baskets overlap a lot, so they are less of a safety net than they look.)

**What could go wrong?** The market could fall a lot for a while. The US dollar could, in a worst case, stop being pegged to the Hong Kong dollar (unlikely, but possible) — though if that happened the Hong Kong dollar would most likely weaken, which would actually *help* the value of your US holdings. US taxes will take 30% of any dividends you receive, and there is a US inheritance-tax trap for foreign investors above a fairly low threshold — on a portfolio this size that trap could cost roughly a fifth of your money if you died holding it, so we have flagged it and suggested a way to reduce it. We have built in defences for all of these.

**How will we actually do it?** We won't dump all the money in on day one. We'll feed it in gradually over 6 to 12 months, so a single unlucky day doesn't define your result. Once invested, we'll check it once a year and only nudge it back on track if something has drifted far from plan.

**The honest caveats.** Every number in this plan is an estimate, not a promise. The market figures come from general knowledge and have not all been checked against primary sources. And because you haven't yet answered our questions, this plan rests on 16 assumptions we made on your behalf — please review them before acting.

*(Word count of this section: ~520 words — within the 800-word limit. No unexplained jargon: "diversification", "bonds", "dividends" and "pegged" are all explained in-line.)*

---

## 7. Open Items Requiring Client Confirmation

This proposal is **not** client-approved. Before acting, the client must confirm or correct the 16 assumptions in `assumptions_policy.md` §3 — in particular:
- **A2 (the −40% drawdown tolerance)** — the single most important input for the equity weight. Note the trade-off in §3.1: keeping the −40% tolerance caps the central return at ~6.5%; accepting a ~−42% tolerance would allow a 70% equity weight and ~7.0%.
- **A3 (the emergency fund)** — added to this list in v2 (R-09); if it does not exist, the cash sleeve and equity weight must change.
- **A7 (tax residency)** — which inverts the entire tax analysis if wrong.
- **A10 (estate-tax exposure)** — the client must either accept the quantified ~USD 27,000 exposure or adopt the UCITS mitigation.

---

## 8. Revision Log (v1 → v2)

All 12 must-fix items from `risk_review.md` are dispositioned below. **All 12 were adopted**; none was rejected. No item required changes to a file owned by another agent (the R-05 fix was implemented by registering a new assumption in `assumptions_policy.md`, which is owned by the Fund Manager).

| Defect | Change made | Location | Adopted? & reason |
|---|---|---|---|
| R-01 (High) | Reduced the equity sleeve 70%→65% (QQQ 8→5, XLK 5→3; +5pp to BND 12→17) so the stressed drawdown stays inside the A2 −40% tolerance; added an explicit note that the plan now sits inside, not at the edge of, the tolerance, and disclosed the resulting return trade-off. | §1.1, §1.2 (A2 row), §2, §2.3, §3.1, §4 (risk 1) | **Adopted (reviewer's option i).** Chose risk reduction over renegotiating the tolerance because A2 is the plan's binding constraint and the client has not confirmed a −42% tolerance. The alternative (option ii) is offered to the client in §3.1/§7. |
| R-02 (High) | Replaced the single opaque drawdown figure with explicit term-by-term arithmetic (equity term + bond term + cash term) that reconciles with the reported range. | §3.1, §3.2 | **Adopted.** The v1 −42% was not derivable from the stated method; the arithmetic is now shown. |
| R-03 (Medium) | Added a second stress scenario (equities −55% and bonds −15% together, 2022-style) and disclosed that a single-scenario estimate understates tail risk. | §3.1, §3.2, §4 (risk 7) | **Adopted.** Feeds the research file's −18% bond drawdown into the stress test. |
| R-04 (Medium) | Recomputed the return blend explicitly, stated the figure is **net** of tax and cost, and aligned the central estimate with the computed midpoint (~6.5%). | §3.1, §3.2 | **Adopted.** The v1 central ~7.5% exceeded the recomputed blend. |
| R-05 (Medium) | Registered the 8–10% equity-return haircut as new assumption **A16** in `assumptions_policy.md`, citing research §2.1 (~10% historical) as the base, so the input is traceable. | §3.1; `assumptions_policy.md` A16 | **Adopted.** Chose to register the haircut (rather than simply cite 10%) to keep the forward-looking conservatism explicit. |
| R-06 (Medium) | Quantified the estate-tax exposure (~USD 27,000, ~21% of portfolio, at the 40% top rate on the ~USD 68,000 above the USD 60,000 exemption); added a concrete mitigation recommendation (UCITS core sleeve) and recorded the residual as a client-acceptance item. | §4 (risk 4), §1.2 (A10 row), §7 | **Adopted.** A10's "managed, not ignored" requirement is now met with a number and an action. |
| R-07 (Medium) | Stated the A8 caps are applied on a **direct** basis; added a look-through technology estimate (~26%); disclosed the VOO/VTI ~85% overlap and justified VTI on small/mid-cap grounds only. | §2 (rows 1–2), §2.2, §2.3, §4 (risk 2) | **Adopted.** Also reduced QQQ/XLK, which lowers look-through tech from ~30% to ~26%. |
| R-08 (Low) | Quantified the dividend-withholding drag: assumed portfolio dividend yield ~1.0%, × 30% = ~0.3pp p.a.; subtracted it in the return estimate. | §3.1, §4 (risk 4) | **Adopted.** |
| R-09 (Low) | Added a liquidity/emergency-fund subsection stating the assumed size (6 months' expenses), currency (HKD) and location (outside the portfolio); added A3 to the §7 confirmation list. | §4 (risk 5), §5.4 (new), §7 | **Adopted.** |
| R-10 (Low) | Clarified the 10% cash sleeve is a **permanent** target weight (removed the "dry powder" framing); disclosed the interim DCA allocation and its lower risk/return profile. | §2 (row 12), §5.2 | **Adopted.** |
| R-11 (Low) | Stated the direction of de-peg risk (HKD weakness would benefit a USD-asset holder); noted the residual risk is a HKD **revaluation**, not a devaluation. | §4 (risk 3) | **Adopted.** |
| R-12 (Low) | Computed the weighted expense ratio (~0.06% p.a.) to substantiate the ≤0.20% claim. | §4 (risk 9) | **Adopted.** |

### 8.1 Acceptance-review fixes (v2 → v2.1)

All five must-fix items from `acceptance_review.md` (Risk Manager, sha256 `265618f0a077…`) are dispositioned below. A-01…A-04 are fixed in this document; A-05 concerns `client_intro.md` (owned by Marketing) and is handed off for T9.

| Defect | Change made | Location | Adopted? & reason |
|---|---|---|---|
| A-01 (Medium) | Restated the §1.1 objective as ~6.5% p.a. achievable under the binding A2 −40% constraint, explicitly below the 7–8% A12 aspiration; added a note to the A12 row in §1.2 and to A12 in `assumptions_policy.md` recording that the default target is not met at the 65% equity weight. | §1.1, §1.2 (A12 row); `assumptions_policy.md` A12 | **Adopted.** Re-optimising to meet A12 would breach A2, so the objective is restated to what the plan actually delivers. |
| A-02 (Low) | Replaced the rounded "~5.5–7.5%" with the computed net range **5.3–7.4%** and added an explicit rounding note (computed 5.34–7.39%). | §3.1 | **Adopted.** Removes the ~0.16pp optimistic rounding of the lower bound. **Propagation required:** `client_intro.md` §4 still states "5.5% to 7.5%" and must be updated to 5.3–7.4% by Marketing (T9) to keep the client version consistent. |
| A-03 (Low) | Relabelled §6 as an **internal summary** and added a cross-reference designating `client_intro.md` as the sole authoritative client-facing document. | §6 | **Adopted (reviewer's option ii).** Keeps the proposal's plain-language section (a T2 requirement) while removing the divergence risk. |
| A-04 (Low) | Added an AMZN classification note disclosing that AMZN is treated as 0% technology on a sector-classification basis and that counting AWS/cloud would raise look-through tech by up to ~2pp (to ~28%, still inside the 35% cap). | §2.2 | **Adopted.** Discloses the judgment without changing the (cap-compliant) figure. |
| A-05 (Low) | **Handed off to Marketing (T9)** — `client_intro.md` omits an inflation/real-return warning present in the professional doc (§4 risk 8). Verified against the `client_intro.md` copy read by the reviewer (sha256 `c9be8744234d…`); the fix must be made by its owner. | `client_intro.md` §5–§6 (Marketing) | **Adopted in principle; not fixable in this file.** `client_intro.md` is owned by Marketing, so the change is registered here and assigned to T9. |

> **Handoff to Marketing (T9) — two required edits to `client_intro.md`.** (1) **A-05:** add one plain-language sentence in §5 or §6 noting that rising prices (inflation of ~2–3% a year) can eat into the real value of the returns. (2) **A-02 propagation:** update §4's "5.5% to 7.5% a year" to **"5.3% to 7.4% a year"** (central ~6.5% unchanged) so the client version matches the corrected professional range. Both edits are to a file owned by Marketing; the Fund Manager cannot write to it.

**Post-revision numerical self-consistency check:** weights sum to 100.0%; HKD amounts sum to 1,000,000; USD amounts sum to 128,204 (rounding only); direct tech 16.0% ≤ 35%; look-through tech ~26% ≤ 35%; single stock 3.0% ≤ 5%; single ETF 25.0% ≤ 25%; stressed drawdown −34.5% to −39.5% within −40%; weighted ER ~0.06% ≤ 0.20%. ✅

---

*End of investment proposal (v2). This document is a planning input and does not constitute investment, legal, or tax advice. All market and tax figures inherit the [VERIFIED]/[UNVERIFIED] tagging of `research_notes.md` and must be re-verified against primary sources (issuer fund pages, IRS, HKMA) before any investment decision.*
