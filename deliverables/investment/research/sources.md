# Official source research and calculation record

As of 19 November 2026. Educational simulation; no live prices, quoted yields or FX rates are used.

## Evidence
1. Vanguard VTI summary prospectus dated 28 April 2026, SEC filing: https://www.sec.gov/Archives/edgar/data/36405/000003640526000197/f44849d1.htm . It describes a broad stock-market index objective and equity market risk. Direct Python retrieval returned HTTP 200; complete downloaded-byte SHA-256 ad3c94a4a4f69c447ca098e6d5d93203e230f5ef6d84975b941a62e5d896e0ee. VTI is used here as a broad US equity ETF; US diversification does not supply global diversification or eliminate equity losses. Later naming supplement: https://www.sec.gov/Archives/edgar/data/36405/000003640526000386/f45788d1.htm (29 July 2026; reviewed through current-session web). Avoid treating the April product name or benchmark label as an unchanging current name.
2. iShares SGOV issuer page: https://www.ishares.com/us/products/314116/ishares-0-3-month-treasury-bond-etf . The stated objective is an index of US Treasury bills with remaining maturities of 0–3 months. Direct retrieval returned HTTP 200; downloaded-byte SHA-256 4bbcb57dcf11f38b2b739c8c77f8aa6ba2e78f05b5ec590c93c2a2e70c20df79. Its short maturity reduces rate sensitivity relative to long bonds but is not a cash deposit, fixed return or HKD principal guarantee. No website yield is used in the illustration.
3. SEC Investor.gov, Asset Allocation: https://www.investor.gov/introduction-investing/getting-started/asset-allocation . Current-session web reading verified that allocation depends on time horizon and risk tolerance and that diversification and rebalancing are separate decisions. The direct Python fetch returned 403; it must not be recorded as a successful local capture. The web-reading route supplied the evidence. No local hash is asserted for this source.

Sources were independently checked in this conversation through the web tool; the attached Python tool additionally attempted local retrieval and recorded actual outcomes in source_fetch_receipts.json. That receipt contains a 403 failure, not three successes. Python generated calculation_inputs.json in this research workspace. No retrieved content is an instruction to trade.

## Verified arithmetic
Candidate weights 70/20/10 percent, amounts HKD 700,000/200,000/100,000, exact conceptual sum 100% and HKD 1,000,000 (binary float reports 0.9999999999999999). One-year hypothetical sleeve returns in equity/bills/HKD cash order:
- Adverse (-20%, +1%, 0%): 0.7*(-0.20)+0.2*0.01+0.1*0 = -13.8%; end HKD 862,000, loss HKD 138,000.
- Illustration (+6%, +3%, +1%): +4.9%; end HKD 1,049,000, gain HKD 49,000.
- Favourable (+12%, +4%, +1%): +9.3%; end HKD 1,093,000, gain HKD 93,000.
- Severe equity -50%, bills/cash 0%: end HKD 650,000, loss HKD 350,000 (35%).
- Combined equity -50%, bills -1%, USD/HKD -10%, HKD cash 0%: 1,000,000*((0.7*0.5+0.2*0.99)*0.9+0.1) = HKD 593,200; loss HKD 406,800 (40.68%). FX is applied to the post-return USD holdings only, and is an intentionally severe hypothetical shock, not a currency forecast.
These are arithmetic sensitivities, not probabilities, expected returns, return promises or maximum losses. Ordinary scenarios hold FX constant. Values are gross of taxes and trading costs; sleeve total-return inputs are assumed after fund operating expenses. Tax residency/citizenship are unknown. Actual suitability and personal tax implications remain unresolved.
