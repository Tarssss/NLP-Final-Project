# Final Sign-Off — US-Listed Portfolio Deliverables

**Document type:** Release sign-off decision (final gate) — **DECISION: SIGN-OFF REFUSED**
**Prepared by:** Risk Manager (release sign-off authority)
**Date of compilation:** 2026 (knowledge cutoff: end of September 2026)
**Scope:** Re-verify, item by item, the disposition of every must-fix item in `acceptance_review.md` (A-01…A-05) against the **current authoritative copies** of the deliverables, then decide whether to release the final package.

> **Boundary.** This is the sign-off gate, distinct from the acceptance review. The acceptance review (`acceptance_review.md`) explicitly reserved the release decision to this role. This document does **not** re-open the acceptance review's findings; it verifies whether they were actually fixed.

---

## 0. Authoritative copies read (not summaries)

All four files were read in full via `shared_read` from the **producers' own workspaces** (the current authoritative copies). Hashes were compared against the hashes declared in the upstream handoffs.

| File | Producer | sha256 (read now) | Declared in handoff | Match? |
|---|---|---|---|---|
| `investment_proposal.md` (v2.1) | fund_manager | `f2091c12552b80f2dab604d4e0cf97e75504556eadf06c51904780f98f01a136` | `f2091c12552b…` (T8) | ✅ |
| `assumptions_policy.md` (v2.1) | fund_manager | `0bc984f8b4e8778fcceb487ee888aa14a217681d571c3638a94d16c804e1794c` | `0bc984f8b4e8…` (T8) | ✅ |
| `client_intro.md` | marketing | `b92ec028f7a4abb4217313611b7f6ca1365e328a445e2742993ce761851adb9c` | `b92ec028f7a4…` (T9) | ✅ |
| `acceptance_review.md` | risk | `265618f0a07787086a251fc8c456e2a9a42e0a0213894db4757b91e17edb9ef0` | `265618f0a077…` (T8/T9) | ✅ |

**No copy divergence found** among the four files — each matches its declared hash, so the re-verification is performed on the current authoritative versions.

> **Stale-basis flag (evidence, not a defect in itself).** `client_intro.md`'s own revision log states its number re-check was performed against `investment_proposal.md` **v2, sha256 `663ee4990c32…`**. The current proposal is **v2.1, sha256 `f2091c12552b…`**. Marketing therefore verified against a **superseded** version of the plan — which is the direct cause of the unfixed item below.

---

## 1. Item-by-item re-verification of A-01…A-05

Status legend: **Fixed** = the required change is present in the authoritative copy; **Partially fixed** = the change is present in one file but a required propagation is missing; **Not fixed** = absent.

| Item | Sev. | Status | Evidence (file + section + quote) |
|---|---|---|---|
| A-01 | Medium | **Fixed** | See §1.1 |
| A-02 | Low | **Partially fixed** | See §1.2 |
| A-03 | Low | **Fixed** | See §1.3 |
| A-04 | Low | **Fixed** | See §1.4 |
| A-05 | Low | **Fixed** | See §1.5 |

### 1.1 A-01 — Objective vs. achievable return (Medium) — **FIXED**
- **Required:** Restate §1.1's objective to the achievable ~6.5% and annotate A12 in the register.
- **Evidence — `investment_proposal.md` §1.1:** "…targeting a **long-run nominal USD return of ~6.5% p.a.** — the level achievable under the binding A2 −40% drawdown constraint, and explicitly **below the 7–8% p.a. aspiration recorded in A12**…" ✅
- **Evidence — `investment_proposal.md` §1.2 (A12 row):** "…**the 7–8% default target is NOT met at the 65% equity weight; the achievable central return is ~6.5%**…" ✅
- **Evidence — `assumptions_policy.md` A12:** "**Acceptance-review note (A-01):** The default target of 7–8% p.a. is **not achievable at the 65% equity weight**; the achievable central return is ~6.5%." ✅
- **Verdict:** The objective sentence, the §1.2 A12 row and the register's A12 now all reconcile. **Fixed.**

### 1.2 A-02 — Optimistic rounding of the return range (Low) — **PARTIALLY FIXED**
- **Required (acceptance review):** Present the computed range (5.3–7.4%) or add a rounding footnote — in the proposal.
- **Required (fund_manager's own disposition, §8.1):** "**Propagation required:** `client_intro.md` §4 still states '5.5% to 7.5%' and must be updated to 5.3–7.4% by Marketing (T9)."
- **Evidence — `investment_proposal.md` §3.1 (FIXED):** "Expected annualised return (**net** of tax and cost) | **~5.3% to 7.4%** (central ~6.4%, stated as ~6.5%)…" plus the rounding note: "The computed net range is **5.34–7.39%**; it is now presented as **5.3–7.4%**… The v2 draft's '~5.5–7.5%' rounded the lower bound up by ~0.16pp and is superseded." ✅
- **Evidence — `client_intro.md` §4 (NOT FIXED):** "The plan expects a long-run return of roughly **5.5% to 7.5% a year** (a middle figure of about **6.5%**), after tax and costs." ❌ — still the superseded range.
- **Evidence — `client_intro.md` revision log (self-contradictory):** "This file's 5.5–7.5% **matches the plan's current stated range**." ❌ — the plan's current stated range is now 5.3–7.4%, so this statement is false.
- **Verdict:** The proposal-side fix is verified, but the **required propagation to the client-facing document was not applied**. The two documents are now **numerically inconsistent** on the headline return range (5.3–7.4% vs. 5.5–7.5%). This is a live cross-document consistency defect (acceptance dimension (a)). **Partially fixed.**

### 1.3 A-03 — Two parallel plain-language summaries (Low) — **FIXED**
- **Required:** Designate `client_intro.md` as the sole client version; relabel or cross-reference proposal §6.
- **Evidence — `investment_proposal.md` §6 heading:** "Plain-Language Summary (**internal summary — the authoritative client version is `client_intro.md`**)" and the A-03 note: "…`client_intro.md` (Marketing) as the **sole authoritative client-facing document**. This §6 is retained only as an **internal plain-language summary**… If the two ever diverge, `client_intro.md` governs." ✅
- **Verdict:** **Fixed.**

### 1.4 A-04 — Look-through technology may be understated (Low) — **FIXED**
- **Required:** Add a note acknowledging the AMZN classification judgment.
- **Evidence — `investment_proposal.md` §2.2:** "**AMZN classification note (A-04):** AMZN is treated as **0% technology** on a standard sector-classification basis… This is a **judgment, not a fact**: AWS is a major cloud/technology business, so if a portion of AMZN were counted as technology, look-through technology would rise by up to ~2pp (to ~28%) — still inside the 35% cap." ✅
- **Verdict:** **Fixed.**

### 1.5 A-05 — Client version omits inflation / real-return risk (Low) — **FIXED**
- **Required:** Add one plain-language sentence on inflation eroding real returns.
- **Evidence — `client_intro.md` §5:** "**A quieter risk: rising prices (inflation).** Prices rising about 2–3% a year slowly reduce what your money can buy, so a 6.5% return is worth less in real terms. Over 25 years, your shares are the main defence against this." ✅
- **Verdict:** **Fixed.**

---

## 2. Independent cross-document numerical re-check (sign-off's own)

Recomputed from the authoritative copies (not taken from any handoff):

| Check | Result | Pass? |
|---|---|---|
| 12 weights sum | 25+15+5+7+3+3+3+2+2+17+8+10 = **100.0%** | ✅ |
| HKD amounts sum | 250+150+50+70+30+30+30+20+20+170+80+100 (k) = **1,000,000** | ✅ |
| Class split | 65 / 25 / 10 | ✅ |
| Drawdown S1 | −55%×65% + 5%×25% = **−34.5%** | ✅ (within −40%) |
| Drawdown S2 | −55%×65% + (−15%)×25% = **−39.5%** | ✅ (within −40%) |
| Weighted ER | 25×.03+15×.03+5×.20+7×.06+3×.09+17×.03+8×.15+10×.09 = **0.055%** | ✅ (≤0.20%) |
| Look-through tech | 25×32%+15×30%+5×50%+3×100%+3+3+2+0 = **26.0%** | ✅ (≤35%) |
| Direct tech | 5+3+3+3+2 = **16.0%** | ✅ (≤35%) |
| Single stock / single ETF | 3.0% / 25.0% | ✅ (≤5% / ≤25%) |
| Estate tax | (128,205−60,000)×40% = **USD 27,282 ≈ 27,000**; 27,282/128,205 = **21.1%** | ✅ |
| **Return range — proposal vs. client** | proposal **5.3–7.4%** vs. client **5.5–7.5%** | ❌ **MISMATCH** |

**Result:** All arithmetic reconciles **except** the headline return range, which is inconsistent between the professional and client documents (the A-02 propagation gap). This is the single cross-document inconsistency in the package.

---

## 3. Sign-off decision

> ## DECISION: **SIGN-OFF REFUSED**

**Reason.** The sign-off condition is that **all** must-fix items pass. Four of five (A-01, A-03, A-04, A-05) are fully fixed and verified. **A-02 is only partially fixed:** the proposal was corrected to the computed range 5.3–7.4%, but the required propagation to `client_intro.md` §4 was **not** applied, leaving the client-facing document stating the superseded range 5.5–7.5%. The two documents are therefore **numerically inconsistent on the headline return figure** — a defect in acceptance dimension (a) (cross-document consistency).

**Unfixed item (blocking this sign-off):**

| ID | File / section | Problem | Severity | Required fix |
|---|---|---|---|---|
| **A-02 (residual)** | `client_intro.md` §4 (and its revision log) | States "5.5% to 7.5% a year"; the authoritative plan now states 5.3–7.4%. The revision log's claim that it "matches the plan's current stated range" is false. | Low (but blocking the "all pass" condition) | Change §4 to "**5.3% to 7.4% a year**" (central ~6.5% unchanged) and correct the revision-log sentence. Owner: Marketing. |

**Note on proportionality.** This is a single Low-severity, one-number propagation. It is trivially fixable and does not affect the plan's substance, arithmetic, or risk disclosure. It is nonetheless a genuine, verifiable cross-document inconsistency, and the sign-off gate is defined as "all items pass" — so the honest decision is to refuse and route the one-line fix back to Marketing rather than to sign off over a known inconsistency.

**Re-sign-off path.** Once Marketing applies the §4 edit (and corrects the revision log), the sign-off authority will re-read the updated `client_intro.md` from Marketing's workspace, confirm the range reads 5.3–7.4%, and issue the release. No other file needs to change.

---

## 4. Delivery manifest (package as it stands — NOT released)

| File | Producer | Role in package | Status |
|---|---|---|---|
| `research_notes.md` | research | Evidence base (5 asset classes, LERS, tax, data gaps) | Complete |
| `assumptions_policy.md` (v2.1) | fund_manager | Assumption register A1–A16 (0 confirmed) | Complete |
| `investment_proposal.md` (v2.1) | fund_manager | The plan (allocation, return/risk, risk register, DCA) | Complete |
| `client_intro.md` | marketing | Plain-language client version | **Needs A-02 propagation** |
| `risk_review.md` | risk | Independent risk review (R-01…R-12) | Complete |
| `acceptance_review.md` | risk | Final acceptance review (A-01…A-05) | Complete |
| `final_signoff.md` | risk | This sign-off decision | Complete |

---

## 5. Residual risks (carried forward, unchanged by this sign-off)

1. **All market/tax figures remain [UNVERIFIED].** Every return, volatility, drawdown, ER, yield and tax threshold is tagged [UNVERIFIED] and must be re-checked against primary sources (issuer fund pages, IRS, HKMA) before any investment decision. This sign-off verifies internal/cross-document consistency, **not** the truth of the underlying data.
2. **No covariance matrix / no Monte-Carlo.** Portfolio volatility and drawdown are two-point deterministic stresses, not a distribution; a worse joint decline than Scenario 2 (−39.5%) is possible.
3. **Return shortfall vs. aspiration.** The plan delivers ~6.5% central, below the 7–8% A12 aspiration; the gap is the cost of the binding A2 −40% constraint. The client must choose between the lower return and a wider tolerance (~−42%).
4. **US estate-tax exposure ~USD 27,000 (~21%).** Unmitigated unless the client adopts the UCITS option or explicitly accepts it.
5. **LERS de-peg tail risk.** Low probability, high impact; direction of risk disclosed (HKD weakness would benefit the USD holder).
6. **DCA interim profile.** During the 6–12 month deployment the portfolio is cash-heavy with lower return and lower drawdown than the stated target profile.

---

## 6. Assumptions requiring client confirmation (open items)

The plan rests on **0 client-confirmed + 16 team default assumptions (A1–A16)**. It is **not client-approved**. The client must confirm or correct, in priority order:

- **A2** — the −40% drawdown tolerance (the single most important sizing input; drives the 65% equity cap and the ~6.5% return).
- **A3** — existence of a separate ~6-month emergency fund outside this portfolio (precondition for the small 10% cash sleeve).
- **A7** — HK tax residency / non-US-person status (inverts the entire tax analysis if wrong).
- **A10** — acceptance of the ~USD 27,000 US estate-tax exposure, or adoption of the UCITS mitigation.
- **A12** — acknowledgement that the 7–8% target is an aspiration, not the plan's expected outcome (~6.5%).
- Remaining assumptions A1, A4, A5, A6, A8, A9, A11, A13, A14, A15, A16 — as registered in `assumptions_policy.md` §3.

---

## 7. Tool-limitation note

- **Tools used:** `shared_read` (1 list + 4 reads) and `file_tool` (1 write). All succeeded on the first attempt — no failures, no retries.
- **No online verification performed.** This is a document-level sign-off; all market/tax figures remain [UNVERIFIED] as flagged upstream. The sign-off verifies internal and cross-document consistency and the disposition of the acceptance-review items, **not** the truth of the underlying market/tax data.
- **No copy divergence found** among the four re-verified files; each matched its declared hash. One **stale verification basis** was found inside `client_intro.md`'s revision log (it cites proposal v2 `663ee4990c32…` while the current proposal is v2.1 `f2091c12552b…`), which is the root cause of the unfixed A-02 propagation.

---

*End of final sign-off. Decision: SIGN-OFF REFUSED — one unfixed item (A-02 propagation to `client_intro.md` §4). This document is a release-gate record and does not constitute investment, legal, or tax advice.*

---

## 交接校验
- `final_signoff.md` → sha256 (see final reply)
- Re-verified authoritative copies (read this session):
  - `investment_proposal.md` → `f2091c12552b`
  - `assumptions_policy.md` → `0bc984f8b4e8`
  - `client_intro.md` → `b92ec028f7a4`
  - `acceptance_review.md` → `265618f0a077`
