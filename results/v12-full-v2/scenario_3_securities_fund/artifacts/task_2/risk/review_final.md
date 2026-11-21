# Final Review — `slides.html` (Semiconductor Cycle Analysis 2027–2030)

**Reviewer:** Risk Manager (independent verification role)
**Date:** 2026-11
**Artifacts reviewed (authoritative copies read directly via `shared_read`, not handoff summaries):**
- `research/slides.html` — sha256 `8b77096f2b04d3af9f4c7c75bec26b8bb85c0c456da45ec655452d02e6a62210` (21,593 chars)
- `research/analysis.md` — sha256 `b4847089a3b9bd9734e8184b4d64370e6b4d58e6a1d3a85a8ba4524391cf4da6` (11,126 chars)
- `research/README.md` — sha256 `cbeaf3c0de3d0dabb200d61613ca0ec2c4f8176519f6227e5387e025cb3aab92`

**Independent render evidence (real Chromium via `browser_check`, not the author's screenshots):**
- `review-slide-01.png` — title slide, 0 console errors, DOM 329 elements, load 1.7–2.0 s.
- `review-slide-02-toc.png` — contents slide (used to evidence F-01).
- Programmatic check on the canonical file: **9 slides, 0 vertical / 0 horizontal overflow on every slide, 0 console errors**; navigation verified `go(0)→next→next→prev→go(8)` produced indices `0,1,2,1,8`; `window.__deck.count = 9`.

**Verdict:** The deck is technically sound (renders cleanly, navigates correctly, self-contained, no external resources) and its data tags faithfully inherit `analysis.md`. However, there are **4 must-fix items** (F-01…F-04), all in the *documentation-vs-implementation consistency* and *content-completeness* dimensions. None are rendering defects.

---

## Must-fix items

### F-01 — Contents page promises 8 sections; the deck has only 7 content slides (numbering mismatch)
- **Severity:** Medium
- **File / location:** `slides.html`, slide 2 "Contents" (`.toc-list`, items `01`–`08`) vs. slide 9 kicker `07 · Conclusion`; cross-check `analysis.md` §4.
- **Problem:** The TOC lists **8** numbered entries, including `07 Counter-Views & Falsification` and `08 Conclusion`. The deck contains only **7** content slides (Demand, Supply, Technology, Geopolitics, Implications, Risks, Conclusion), and the on-slide kickers run `01`–`07`. There is **no slide whose kicker is `07 · Counter-Views`**, and the Conclusion slide is kicker `07` while the TOC calls it `08`. The TOC therefore advertises a section that does not exist and is off-by-one from item 07 onward.
- **Suggested fix:** Either (a) add a dedicated "Counter-Views & Falsification" slide and renumber the Conclusion to `08`, or (b) reduce the TOC to 7 entries and renumber so TOC numbers match the kickers exactly. Whichever is chosen, TOC count must equal the number of content slides.

### F-02 — Counter-views content is under-represented relative to `analysis.md` §4
- **Severity:** Medium
- **File / location:** `slides.html` slide 3 (scenario pills only) and slide 9 (falsification line only); source `analysis.md` §4.1 (bull ~25%), §4.2 (bear ~25%), §4.3 (falsification for J1–J5).
- **Problem:** `analysis.md` devotes a full section to counter-views: the bull thesis (inference/edge-AI explosion, §4.1), the bear thesis (Goldman "too many semiconductors and not enough data center shells", §4.2), and explicit falsification conditions for each judgment (§4.3). The deck compresses the bull/bear theses into a single one-line scenario note on slide 3 and keeps only the falsification conditions on slide 9. The TOC (F-01) claims a "Counter-Views & Falsification" section, so the gap is also a promise-vs-delivery mismatch.
- **Suggested fix:** Add a counter-views slide presenting the bull and bear theses with their probabilities and the J1–J5 falsification conditions, or explicitly fold the counter-view content into the Conclusion slide and remove the separate TOC entry.

### F-03 — Truncated Goldman quote placed in a bullish card changes its meaning
- **Severity:** Low–Medium
- **File / location:** `slides.html` slide 3, card "AI / leading-edge — strong", bullet: `Goldman: "not enough data center shells by 2028" [VERIFIED] [t1 §1.1]`; source `analysis.md` §4.2.
- **Problem:** The full Goldman view in `analysis.md` §4.2 is *"too many semiconductors and not enough data center shells"* — a **bearish** framing (chip supply outruns physical build-out). The slide quotes only the second half and places it inside the **bullish** "AI / leading-edge — strong" card, dropping the "too many semiconductors" half. A reader sees a bullish-sounding data point that, in the source, is used as bear-case evidence. This is a selective quotation that can mislead.
- **Suggested fix:** Quote the full phrase, or move the bullet to the risk/bear context (slide 8 or the counter-views slide), and keep the `[t1 §1.1]` trace.

### F-04 — Inline JS comment contradicts the actual click behaviour (and the README)
- **Severity:** Low
- **File / location:** `slides.html`, `<script>`, comment `// click to advance (left third = back, rest = forward)`; code `if(x < 0.25) prev(); else next();`; `README.md` "Click → right 75% of screen advances, left 25% goes back".
- **Problem:** The comment says "left third" (≈33%) but the code uses `x < 0.25` (left quarter), which matches the README's "left 25%". The comment is wrong and is the only place the two disagree; a maintainer reading the comment would mis-document the behaviour.
- **Suggested fix:** Change the comment to `// click to advance (left quarter = back, rest = forward)`.

---

## Optional / advisory (not blocking)

- **F-05 (Low, optional):** The deck omits `analysis.md` §5 (traceability matrix) and §6 (data gaps) as slides; the data-quality caveat appears only on the title slide. Consider a short "Data gaps & verification status" slide so the ESTIMATE-heavy nature of the figures is visible on the deck itself, not only on slide 1.
- **F-06 (Low, optional):** Slide 9 traces J5 as `[t3 §3–§5]` while `analysis.md` §5 lists `[t3 §5, §3, §4]`. Semantically equivalent; align for exactness if a strict traceability audit is required.

---

## Dimensions checked (per acceptance criteria)

| # | Dimension | Result |
|---|---|---|
| 1 | Content accuracy & source attribution | **Pass with F-03.** Every figure/judgment traces to `analysis.md`; `VERIFIED`/`ESTIMATE` tags preserved on-slide. One truncated quote (F-03). |
| 2 | Investment implications & risk sufficiency | **Pass with F-02.** Implications (slide 7) and the R1–R6 trigger+monitoring table (slide 8) faithfully mirror `analysis.md` §2–§3; counter-views under-represented (F-02). |
| 3 | HTML rendering & paging | **Pass.** Independently reproduced in real Chromium: 9 slides, 0 console errors, 0 overflow, keyboard/click/touch navigation functional. |
| 4 | Document-vs-slide consistency | **Fail (must-fix).** TOC/kicker numbering mismatch (F-01); JS comment vs code/README mismatch (F-04). |

## Independent verification note
The author's handoff claimed "9/9 slides, 0 console errors, 0 overflow". I re-ran the render on the **canonical file** (hash-matched to the author's declared `8b77096f2b04`) and **independently confirmed** all three claims. The must-fix items above are *not* rendering defects and were not caught by the author's own checks — they are consistency/completeness issues visible only on cross-reading the deck against `analysis.md` and `README.md`.

*End of review.*
