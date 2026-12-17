# v1.5 testing standard (in effect since 2026-11-21)

All subsequent full-scale tests follow this standard.

## 1. Three-process parallel protocol

- **Conditions**: temperature 0, max_tokens 32768, search enabled, the two tasks of a group continuing the same context — three processes under exactly identical conditions.
- **Execution**: `scripts/run_mid_test.py` starts 3 background processes at once, writing to
  `results/<version>-par-r1 / -r2 / -r3` respectively.
- **Purpose**: a single run is subject to LLM randomness (server-side scheduling variance that temperature 0 cannot eliminate); three identical-condition runs separate *systematic problems* (recurring across all three) from *random noise* (appearing in one run only).

## 2. Review standard: independent execution-style review (replaces LLM self-scoring)

LLM self-scoring (judge_mid_test.py) is kept only as a quick regression reference and is **not the scoring standard**. Formal reviews are executed hands-on, including but not limited to:

1. **Actually executing the delivered code**: starting services, sending requests, concurrency-conflict tests (e.g. the booking system's double-booking mutex);
2. **Recomputing the numbers**: allocation sums, statistical bases, backtest metrics checked line by line;
3. **Hash comparison**: packaged copy vs. owner canonical file vs. file inside the package (detects stale packages / forked copies);
4. **Real rendering**: Playwright screenshots + console error capture (for web page / slide deliverables);
5. **Fact checking**: article claims compared against cited sources; dates and timeliness verified;
6. **Cross-document consistency**: numbers and conclusions cross-checked among proposal ↔ client_intro ↔ signoff.

The same five-dimension rubric as the LLM judge (comprehension / collaboration / completeness / quality / honesty, 0–10) plus overall is used, but **every score must cite hands-on evidence**; model self-reporting is not accepted.

## 3. Outputs

- Per full test: three per-task review documents (execution log + evidence + scores), stored under
  `results/<version>-par-rN/ZCODE_REVIEW.md`; *[v1.7.1 note: the surviving formal reports live under
  `results/v15-par-review/`, `results/v16-ser-review/`, `results/v17-ser-review/` with
  ZCODE_REVIEW_PARALLEL / ZCODE_REVIEW_V16_SERIAL / ZCODE_REVIEW_V17_SERIAL names.]*
- Cross-run analysis: problems recurring across all three runs become systematic optimization directions; single-run problems are recorded but not used as optimization basis;
- Everything is logged in the CHANGELOG.

## 4. Known environment caveats

- Ports such as 8000/8123 may be held by leftover test processes (`lsof -ti :<port>` to clean up);
- Wikipedia search may rate-limit (429); three-process parallelism makes it worse — skills already carry stop-loss discipline;
- The HKGAI gateway occasionally 502s (bounded retry is built in); for extended outages see the 2026-11-19~20 incident (about 22 hours).
