# Simulated US-stock investment proposal

19 November 2026 | Teaching case, no orders or authorization to trade

## Decision and assumptions
For the supplied scenario (age 25, HKD 1,000,000, interest in US stocks), examine a 70% broad US-equity / 20% short US Treasury-bill / 10% HKD-cash portfolio. This is a candidate for discussion, not a conclusion that age determines suitability. The ask_user exchange received a generic scripted testing answer, not confirmation of a real person's horizon, emergency reserve or tolerance.

Default horizon is 10 years; emergency reserves and high-interest debt are handled separately; spending/reporting currency is HKD; no borrowing, derivatives, short sales or assumed future contributions. Tax residency and citizenship are unknown. Someone needing this capital soon or unable to bear a HKD 350,000–406,800 stress loss should reduce equities and secure spending needs before considering implementation. The full nine-default register is assumptions.md.

## Allocation and rationale
| Sleeve | Weight | Initial HKD equivalent | Purpose and limitation |
|---|---:|---:|---|
| VTI broad US equity ETF | 70% | 700,000 | Long-horizon company-earnings exposure across US stocks; reduces single-company selection risk, but can still fall sharply and is not global diversification |
| SGOV short US Treasury-bill ETF | 20% | 200,000 | Short-maturity USD reserve sleeve and rebalancing resource; exposed to reinvestment, market/operational and FX risk, not a fixed deposit or guaranteed HKD value |
| HKD cash | 10% | 100,000 | Spending buffer and avoids forced immediate currency conversion; loses purchasing power if inflation exceeds interest |
| Total | 100% | 1,000,000 | No leverage |

VTI's broad-stock objective is documented in its SEC prospectus; SGOV's issuer describes bills of 0–3 months [1–2]. This simple allocation is a teaching choice, not optimized from a measured return distribution. The 30% reserve sleeves cushion some stock risk but do not cap losses. US stock holdings can retain technology and mega-cap concentration. A future suitability discussion should examine adding non-US exposure if geographic diversification is desired.

## Hypothetical one-year sensitivity
Returns below are invented modelling inputs, not current yields, forecasts, guaranteed returns or probabilities. They are total-return sleeve inputs assumed after fund operating expenses, before personal taxes and trading costs; the first three rows hold USD/HKD unchanged. No live price, exchange rate or share quantity is used.

| Scenario | Equity / bills / HKD cash inputs | Portfolio return | End HKD | Gain or loss HKD |
|---|---|---:|---:|---:|
| Adverse | -20% / +1% / 0% | -13.8% | 862,000 | -138,000 |
| Illustration | +6% / +3% / +1% | +4.9% | 1,049,000 | +49,000 |
| Favourable | +12% / +4% / +1% | +9.3% | 1,093,000 | +93,000 |

Weighted return = 0.70*r_equity + 0.20*r_bills + 0.10*r_cash. For example 0.70*6% + 0.20*3% + 0.10*1% = 4.9%. Values were calculated using the research tool and will be independently reviewed.

Severe stress: equities -50%, bills and cash 0% gives 1,000,000*(0.70*0.50+0.20+0.10) = HKD 650,000, a HKD 350,000 loss (35%). Combined stress: equities -50%, bills -1%, USD/HKD -10%, cash 0% gives 1,000,000*((0.70*0.50+0.20*0.99)*0.90+0.10) = HKD 593,200, a HKD 406,800 loss (40.68%). FX affects the post-return USD sleeves, not the HKD cash. The currency shock is an analytical stress, not a forecast. Actual losses can exceed both examples.

## Operating rules and risks
Check annually and when equity weight is at or below 65% or at or above 75%; review circumstances first, then consider restoring 70/20/10 while accounting for fees, spreads, taxes and liquidity. These are monitoring rules, not automatic trading instructions. Avoid reactive borrowing or concentration after losses. Actual implementation would require confirming reserve needs, time horizon, loss capacity, account access, instrument suitability and current disclosures. The source of funds and personal tax treatment, including possible withholding and estate implications, require individual review; no tax rate is assumed.

Stock-market drawdowns, USD/HKD changes, concentration, inflation, trading spreads, ETF tracking and liquidity risk can affect results. Short bills can face lower reinvestment yields. Fixed spending needs should be matched separately. No security-level target price, return promise or claim of capital protection is made.

## Official evidence and audit trail
[1] Vanguard, VTI summary prospectus, 28 April 2026: https://www.sec.gov/Archives/edgar/data/36405/000003640526000197/f44849d1.htm ; naming supplement 29 July 2026: https://www.sec.gov/Archives/edgar/data/36405/000003640526000386/f45788d1.htm .
[2] iShares SGOV official fund page, accessed 19 November 2026: https://www.ishares.com/us/products/314116/ishares-0-3-month-treasury-bond-etf .
[3] SEC Investor.gov, Asset Allocation, accessed 19 November 2026: https://www.investor.gov/introduction-investing/getting-started/asset-allocation . It explains horizon/tolerance, diversification and rebalancing; it does not endorse this allocation.

Research/sources.md records current-session verification routes. Two local source fetches succeeded and Investor.gov returned 403 locally; the latter was read through the web tool. All market data are deliberately unnecessary to this sensitivity model. Final educational release is conditional on independent risk review; real implementation is outside this simulation.
