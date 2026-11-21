# Final Acceptance Review — US-Listed Portfolio Deliverables

**Document type:** Final acceptance review (independent verification) — **NOT a sign-off / approval**
**Prepared by:** Risk Manager (acceptance reviewer)
**Date of compilation:** 2026 (knowledge cutoff: end of September 2026)
**Scope:** Verify the three client-facing deliverables against the task's four acceptance dimensions:
(a) cross-document numerical consistency; (b) coverage of all user requirements; (c) adequacy of risk disclosure; (d) data traceability.

> **Explicit boundary (per task instruction).** This review is an *acceptance review only*. It must **not** be merged with, or read as, a release sign-off. No "Approved" status is conferred here; the decision to release remains with the sign-off role.

---

## 0. Authoritative copies read (not summaries)

All four files were read in full via `shared_read` from the **producers' own workspaces** (the current authoritative copies), and each hash was compared against the hash declared in the upstream handoff. **No copy divergence was found** — every file matches its declared hash, so the review is performed on the current authoritative versions.

| File | Producer | sha256 (read) | Matches declared? |
|---|---|---|---|
| `investment_proposal.md` (v2) | fund_manager | `663ee4990c32d60f65488b11ff8c73ecb291e9bdac2020ef4064e004b63dc0c1` | ✅ (`663ee4990c32…`) |
| `assumptions_policy.md` (v2) | fund_manager | `2623d180dae0d65a1fa48ff2204f8378dafba68288aa87233e8bf7ac1d662a72` | ✅ (`2623d180dae0…`) |
| `client_intro.md` | marketing | `c9be8744234d4a6ae68f0f447998760780dbebdf735ab1aef13b34caddefcca1` | ✅ (`c9be8744234d…`) |
| `research_notes.md` | research | `f82fcf8bdf8be31dd449b1d2a85a2d52e36e09bb27b18899c9507fa2d3b5b8ba` | ✅ (`f82fcf8bdf8b…`) |

---

## 1. Dimension (a) — Cross-document numerical consistency

Every material number was compared line-by-line across `investment_proposal.md` (the plan), `client_intro.md` (the client version) and `assumptions_policy.md` (the register). Results:

| Item | Proposal | Client intro | Register | Verdict |
|---|---|---|---|---|
| Total invested | HKD 1,000,000 / USD 128,205 | HKD 1,000,000 / USD 128,205 | n/a | ✅ |
| 12 holding weights | 25/15/5/7/3/3/3/2/2/17/8/10 | identical | n/a | ✅ |
| Weight sum | 100.0% | 100.0% | n/a | ✅ |
| HKD amount sum | 1,000,000 | 1,000,000 | n/a | ✅ |
| USD amount sum | 128,204 (≈128,205, rounding) | 128,205 | n/a | ✅ (rounding disclosed) |
| Class split | 65 / 25 / 10 | 65 / 25 / 10 | n/a | ✅ |
| Expected return | 5.5–7.5% (central ~6.5%), net | 5.5–7.5% (central ~6.5%), after tax & cost | A12 target 7–8% | ⚠️ see A-01 |
| Stressed drawdown | −34.5% to −39.5% | −34.5% to −39.5% | A2 −40% | ✅ |
| Dividend drag | ~0.3pp | ~0.3% | A15 | ✅ |
| Estate-tax exposure | ~USD 27,000 (~21%) | ~USD 27,000 (~21%) | A10 | ✅ |
| Weighted cost | ~0.06% | ~0.06% | A13 ≤0.20% | ✅ |
| DCA | ~HKD 83,333/mo, 6–12 mo | ~HKD 83,333/mo, 6–12 mo | A9 | ✅ |
| Assumption count | 16 (A1–A16), 0 confirmed | 16, 0 confirmed | 16 (A1–A16) | ✅ |

**Independent arithmetic re-computation (reviewer's own):**
- Weights: 25+15+5+7+3+3+3+2+2+17+8+10 = **100.0%** ✅
- HKD: 250+150+50+70+30+30+30+20+20+170+80+100 (thousands) = **1,000,000** ✅
- Drawdown S1: −55%×65% + 5%×25% = −35.75% + 1.25% = **−34.5%** ✅
- Drawdown S2: −55%×65% + (−15%)×25% = −35.75% − 3.75% = **−39.5%** ✅ (inside −40%)
- Return blend: 65%×8–10% + 25%×2–3% + 10%×0–5% = 5.2–6.5 + 0.5–0.75 + 0–0.5 = **5.7–7.75% gross**; less 0.3pp + 0.06pp = **5.34–7.39% net** (stated 5.3–7.4%) ✅
- Weighted ER: 25×.03 + 15×.03 + 5×.20 + 7×.06 + 3×.09 + 17×.03 + 8×.15 + 10×.09 = **0.055%** (stated ~0.06%) ✅
- Look-through tech: 25×32% + 15×30% + 5×50% + 3×100% + 3 + 3 + 2 + 0 = **26.0%** ✅ (≤35%)
- Direct tech: 5+3+3+3+2 = **16.0%** ✅ (≤35%)
- Estate tax: (128,205 − 60,000) × 40% = **USD 27,282 ≈ 27,000**; 27,000/128,205 = **21.1%** ✅

**Conclusion (a):** The three documents are numerically consistent. All sums, caps and stress arithmetic reconcile. One objective-vs-achievable-return inconsistency remains (A-01).

---

## 2. Dimension (b) — Coverage of all user requirements

| Requirement | Where delivered | Verdict |
|---|---|---|
| Research / evidence base | `research_notes.md` (5 asset classes, LERS, tax, data gaps) | ✅ |
| Allocation with rationale | `investment_proposal.md` §2 (per-holding rationale column) | ✅ |
| Risk explanation | `investment_proposal.md` §4 (10-risk register) | ✅ |
| Plain-language introduction | `client_intro.md` (9 sections) + proposal §6 | ✅ (see A-03) |
| Key assumptions & decisions disclosure | `assumptions_policy.md` A1–A16 + proposal §1.2/§7 + client_intro §8 | ✅ |
| Not-client-approved status disclosed | proposal §1.1 status note, §7; client_intro §8/§9 | ✅ |

**Conclusion (b):** All five mandated user requirements are present and traceable. No requirement is missing.

---

## 3. Dimension (c) — Adequacy of risk disclosure

Checked against the required disclosure set (market, concentration, liquidity, FX, tax, worst-case):

| Risk | Proposal | Client intro | Verdict |
|---|---|---|---|
| Market / systematic | §4 risk 1, §3.2 | §5 | ✅ |
| Concentration (direct + look-through) | §2.2, §4 risk 2 | §3 (VOO/VTI overlap) | ✅ |
| Liquidity / emergency fund | §4 risk 5, §5.4 | §7 | ✅ |
| FX / LERS + de-peg direction | §4 risk 3 | §5 | ✅ |
| Tax (dividend withholding + estate) | §4 risk 4 | §8 | ✅ |
| Worst-case scenario (−34.5%/−39.5%) | §3.1–3.2 | §5 | ✅ |
| Interest-rate / duration | §4 risk 7 | §5 (implicit, 2022 scenario) | ✅ |
| Inflation / real return | §4 risk 8 | — | ⚠️ see A-05 |

**Conclusion (c):** Risk disclosure is adequate and, in the professional document, comprehensive. The client version omits an explicit inflation/real-return warning (A-05, Low).

---

## 4. Dimension (d) — Data traceability

- Every material figure in the proposal carries a **[VERIFIED]** / **[UNVERIFIED — see Data Gaps]** tag inherited from `research_notes.md`, and the proposal states this convention explicitly in its header.
- Spot-checks of cited sources all resolve correctly: bond return 2–3% → research §2.3 ✅; cash 0–5% → §2.5 ✅; equity vol 15–18% → §2.1 ✅; bond vol 5–6% → §2.3 ✅; LERS band → §3 ✅; 30% withholding → §4.1 ✅; USD 60k estate threshold → §4.2 ✅.
- The one previously-untraceable input (the 8–10% equity haircut) is now registered as **A16** with its basis stated (research §2.1 ~10% historical) — the R-05 fix is verified as effective.
- `research_notes.md` §6 lists 10 explicit data gaps; the proposal and register both instruct re-verification against primary sources (issuer pages, IRS, HKMA) before any decision.

**Conclusion (d):** Data traceability is sound. No orphan figures were found.

---

## 5. Must-fix items

> Severity scale: **High** = blocks acceptance; **Medium** = should be fixed before release; **Low** = advisory, non-blocking.
> **No High-severity items were found.** One Medium and four Low items are listed below.

### A-01 — Objective states a return target the plan does not meet (Medium — must fix)
- **File / section:** `investment_proposal.md` §1.1 (Objective) and §1.2 (A12 row); `assumptions_policy.md` A12.
- **Problem:** §1.1 states the objective as "targeting a long-run nominal USD return of ~7–8% p.a. (A12)", but the plan's own estimate is ~6.5% (§3.1). The shortfall is disclosed in §3.1/§7, yet the objective sentence and the register's A12 default (still "7–8% p.a.") are left unreconciled, so a reader taking the objective at face value would be misled about what the plan actually delivers.
- **Suggested fix:** Restate §1.1's objective as "~6.5% p.a. achievable under the binding A2 −40% constraint (below the 7–8% aspiration)", and add a one-line note to A12's default in the register recording that the default target is not met at the 65% equity weight. (Alternatively, re-optimize the plan to meet A12, but that would breach A2.)

### A-02 — Return range is rounded optimistically (Low — advisory)
- **File / section:** `investment_proposal.md` §3.1 (Expected return row).
- **Problem:** The computed net range is 5.34–7.39%, but it is presented as "~5.5% to 7.5%". The lower bound is rounded up by ~0.16pp, which slightly overstates the downside-protected return.
- **Suggested fix:** Present the computed range (5.3–7.4%) or add a footnote stating the rounding convention.

### A-03 — Two parallel plain-language summaries (Low — advisory)
- **File / section:** `investment_proposal.md` §6 vs. `client_intro.md`.
- **Problem:** Both documents contain a client-facing plain-language text. The task designated `client_intro.md` as the sole client-facing document, yet the proposal retains a competing §6. They are currently consistent, but two parallel texts risk future divergence.
- **Suggested fix:** Designate `client_intro.md` as the single authoritative client version and replace proposal §6 with a cross-reference to it (or explicitly label §6 as an internal summary).

### A-04 — Look-through technology exposure may be understated (Low — advisory)
- **File / section:** `investment_proposal.md` §2.2 (look-through estimate).
- **Problem:** AMZN is assigned 0% technology on the ground that it is "consumer-discretionary", but AWS is a major cloud/technology business (research §1.3 itself classifies AMZN as "Consumer Discretionary / Cloud"). Treating it as 0% tech may understate true look-through technology exposure (still inside the 35% cap either way).
- **Suggested fix:** Add a note acknowledging the classification judgment, or include a portion of AMZN in the look-through technology figure.

### A-05 — Client version omits inflation / real-return risk (Low — advisory)
- **File / section:** `client_intro.md` §5–§6.
- **Problem:** The client version explains market, concentration, FX, tax and estate risk, but does not mention that inflation (2–3% p.a., A13) erodes real returns — a risk the professional document covers (§4 risk 8).
- **Suggested fix:** Add one plain-language sentence noting that rising prices can eat into the real value of the returns.

---

## 6. Summary

- **Dimensions covered:** (a) numerical consistency ✅, (b) user-requirement coverage ✅, (c) risk-disclosure adequacy ✅, (d) data traceability ✅.
- **Must-fix items:** **5** (A-01 Medium; A-02–A-05 Low). **No High-severity / blocking items.**
- **Numerical re-check (reviewer's own):** weights = 100.0%; HKD = 1,000,000; drawdown −34.5%/−39.5% within −40%; weighted ER 0.055% ≤ 0.20%; look-through tech 26% ≤ 35%; single stock 3% ≤ 5%; single ETF 25% ≤ 25%. All pass.
- **Verdict:** The deliverables are internally consistent, complete against the stated requirements, and adequately disclose risk. Acceptance is recommended **subject to fixing A-01**; A-02–A-05 are advisory. **This is an acceptance review, not a sign-off** — the release decision is reserved to the sign-off role.

---

## 7. Tool-limitation note

- **Tools used:** `shared_read` (1 list + 4 reads) and `file_tool` (1 write). All succeeded on the first attempt — no failures, no retries.
- **No online verification performed.** This is a document-level acceptance review; all market/tax figures remain **[UNVERIFIED]** as flagged upstream. The review verifies internal consistency and traceability, **not** the truth of the underlying market/tax data.
- **No copy divergence found** — all four files matched their declared hashes, so no stale-copy risk affected this review.

---

*End of acceptance review. This document is a verification input and does not constitute investment, legal, or tax advice, nor a release sign-off.*
