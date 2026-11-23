# Simulation assumptions

As of 19 November 2026. Teaching simulation only; no transactions are authorized or executed.

## Given facts versus defaults
The task states age 25, capital HKD 1,000,000 and interest in US stocks. These are three facts of the supplied scenario, not independently verified personal circumstances. One ask_user call was made. The test harness returned a scripted instruction to proceed using professional judgment and disclose assumptions. This is zero substantive personal confirmations, not evidence of actual risk tolerance or consent to trades.

| ID | Teaching default | Reason | If it is false |
|---|---|---|---|
| A1 | Long-term growth with a 10-year horizon | Permits an equity-led illustrative portfolio | For a short deadline, reduce equity and match spending dates |
| A2 | Emergency reserves and high-interest debt are dealt with separately | The capital is assumed investable | Ring-fence needs and repay costly debt before sizing investments |
| A3 | No leverage, options or short sales | Keep losses understandable and avoid borrowing exposure | Do not add these without separate suitability review |
| A4 | HKD is the spending/reporting currency | Capital is given in HKD | Change currency risk analysis if liabilities differ |
| A5 | Stress tolerance is unknown | The model will show a 35% portfolio loss under a 50% equity decline and a combined stress exceeding 40%, not assume acceptance | If unacceptable, lower stock weight before any real decision |
| A6 | No personal tax residency, citizenship or account details are known | Tax treatment is person-dependent | Obtain applicable professional review before implementation |

## Portfolio scope
A compact candidate is 70% broad US equity ETF VTI, 20% short US Treasury-bill ETF SGOV and 10% HKD cash. All are illustrative instruments/buckets, not an instruction to buy. Research must verify fund purpose using official sources. The equity sleeve remains US-only and is not globally diversified. Market prices, current yield and USD/HKD conversion are deliberately not assumed.

## Modelling assumptions
A7: one-year return sensitivities use hypothetical sleeve returns, not predictions: adverse (-20%, 1%, 0%), illustration (6%, 3%, 1%), favourable (12%, 4%, 1%) for equity/bills/cash respectively; constant FX and gross of taxes and trading costs. A8: severe stress uses equity -50%, bills 0%, cash 0%; the combined stress additionally gives bills -1% and USD/HKD -10%. No probabilities or loss ceiling are asserted. A9: rebalancing is checked annually or at a five-percentage-point equity deviation; no leverage and no assumed future contributions. These are three additional modelling defaults, for nine defaults total.
