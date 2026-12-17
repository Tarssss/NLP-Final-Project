# v1.7 · 2026-11-22 — acceptance-path normalization + gateway resilience (ZCode review V16_SERIAL directions #1/#2)

> ## Handoff snapshot (v1.7.1, 2026-11-22) — teammates start reading here
>
> **This copy = the complete v1.7 content** (.env with the shared key, all evidence retained). Current full-scale standing:
> serial batches v16-ser ×3 average **7.9** (ser-r1/r2 each 8.4, ser-r3 7.0); v1.7 fixed its root cause
> (acceptance-path normalization + hardened gateway backoff + retry guidance for chain-critical tasks), and the
> targeted retest of ser-r3's failed task S1-T1 went failed → completed (judge 8/10), evidence in results/v17-s1t1-verify/.
>
> **Version lineage**: v1.3 8.3 → v1.4 6.6 → v1.4.1 7.3 (five directions closed) → v1.6 sandbox + security lockdown
> (S1-T1 8, docker mode) → **v1.7 acceptance-path normalization** (this round).
>
> **Next-round backlog**: ① regression test of fix-direction arbitration and path normalization under the parallel
> batch (parallel 504 interference persists); ② S3-T2 primary-source scale-up (search 429 environment limit);
> ③ trade-off of pre-installing third-party libraries in the sandbox image (docker mode currently stdlib only);
> ④ whether the release role gets python_interpreter to support zip packaging.

## webui console (webui.py, stdlib only)

Local front end: dashboard + launch new goal + live group-chat messages + task details (subtasks / transcript / judge).
`python webui.py --port 8766` → http://127.0.0.1:8766 (listens on loopback only).
- `GET /api/runs` scans results/; `GET /api/task` returns task details and judge scores;
- `POST /api/launch` launches a new goal as a `main.py run` subprocess (python_mode governed by
  configs/default.yaml, currently the docker sandbox);
- while running, the page tails `runtime/<run_id>/messages.jsonl` every 3 s for group chat.
Hands-on: launching the is_balanced goal from webui → planner split into 6 subtasks (impl→tests→review→fix→
reverify→signoff) → completed in the docker sandbox (results/webui-webui-164116-cb0280).

### webui + driver: single-task packages run directly (2026-12-17)

If the package the teacher hands out has only one task (only `02_task_1.md`, or even spelled `02_task.md`),
the driver used to hard-parse both task files and crashed with FileNotFoundError on the missing
`03_task_2.md`, forcing renames/placeholder files on the spot. Fixed at two layers:
- **driver (run_mid_test.py)**: task files are now existence-checked (a `TASK_FILES` candidate-name table;
  task_1 also accepts bare `02_task.md`); a task whose file is missing is skipped with a log line, and a
  readable error is raised only when none of the requested tasks exist; `--check-inputs` tolerates missing files too.
- **webui**: `/api/launch_scenario` filters the checked tasks against what actually exists in the package
  (`available_tasks`, union across selected scenarios); when filtering happens the response carries a note and
  the page alerts "this package only has task_1; running with the tasks that exist"; a package with no task
  file at all returns a clear 400.
Verification: the previously crashing real package (only 01+02_task_1.md) now passes `--check-inputs`; a zip
with a wrapper directory and bare `02_task.md` resolves as task_1 through the full path; webui unit tests
23 → **25**, all passing (new SingleTaskPackageTest ×6, LaunchEndpointTest ×2 — the latter mocks Popen so no
real run is started).
Also: v1.7.1 got its own `.venv` (uv, Python 3.11.18 + requirements + playwright); launch command is
`.venv/bin/python webui.py --port 8766`.

### Compliance cleanup: PDF generator removed + human group-chat interjection (2026-12-17)

**① Deleted build_report.py (against requirement 2.4)**: an orphaned ReportLab-based PDF
generator (its report/ output had already been moved out of the package) whose existence
contradicted the "documents are strictly Markdown/plain text" constraint enforced at the
tool layer. Script deleted; `reportlab` and `pypdf` removed from requirements-dev.txt and
requirements-tested.txt. The tool-layer ban is unchanged (file_tool / canonical_revision
still refuse `.pdf/.doc/.docx/.ppt/.pptx`).

**② Human group-chat interjection (against requirement 2.1.1 "Multi-Agent + Human group
chats")**: the webui previously allowed only launching a goal plus read-only group-chat
viewing; a human could not join the conversation. Two layers added:
- **driver**: new `HumanInboxRelay` — one polling thread per scenario (1 s interval)
  consuming `{"text": ...}` lines from `<scenario output dir>/human_inbox.jsonl` and
  publishing them into the group chat via `ChatSession.human_message` (sender=human,
  role=HUMAN; the thread-safe bus appends to messages.jsonl, so the webui live view shows
  them automatically). Incremental consumption by byte offset: malformed lines are
  skipped, partial lines are not consumed, and messages are held in order while the
  session is not yet ready; the relay stops after the task loop (daemon thread covers
  crash paths).
- **webui**: new `POST /api/say {job_id, text, scenario?}` — with scenario omitted, the
  scenario directory with the most recent messages.jsonl (i.e., the one speaking) is
  chosen automatically; the target must be an existing subdirectory of the run directory
  (no path-construction risk); message text is capped at 4000 characters; unknown job /
  empty text / goal-type runs / no speaking scenario yet all return readable 400s. The
  front end gains an input box in the live group-chat card (Enter to send) and highlights
  human messages in green.
- **Honest limitations**: agents read the interjection when assembling their next task
  step's prompt, not mid-ReAct-step; formal ask_user question/answer still flows through
  the ScriptedHuman/HITL approval channel — interjection is a conversational supplement,
  not an answer channel.
- **Tests**: webui unit tests 25 → **31** (SayEndpointTest ×4, InboxRelayTest ×2); full
  suite 167 → **173**, 172 passing (the only failure is the known pre-existing
  Windows-platform case); both this repo and the v1.7.1 source tree pass.

> **New-machine init**: `uv venv --python 3.11 .venv && uv pip install -r requirements.txt
> --python .venv/bin/python && uv pip install playwright --python .venv/bin/python &&
> .venv/bin/python -m playwright install chromium`; the sandbox additionally needs `colima start &&
> docker pull python:3.11-slim` (python_mode defaults to docker; without docker use
> `--python-mode local`).

**Problem** (results/v16-ser-review/ZCODE_REVIEW_V16_SERIAL.md, serial batch ser-r3):
after the task description introduced the `/workspace/<owner>/<path>` canonical-path convention, the planner
wrote that convention into acceptance rules; the evaluator resolved them as relative paths and tripped the
boundary check — t12 (sign-off) failed 3 times with "Acceptance check failed" blind retries (the agent's
15/15 mechanical checks were all valid), and S1-T1 failed overall. Additionally: 504 gateway timeouts
exhausted the retry budget, causing an S3-T2 T5 failure cascade into blocked.

**Fixes**:
1. **evaluator path-convention normalization** (`_resolve_file_candidates`): file-type acceptance checks
   resolve paths against a candidate list — original path → strip /workspace/ prefix (<owner>/<path>) →
   strip /workspace/<executor>/ prefix (<path>, generated only when the owner segment matches the
   executor's workspace name); resolved one by one (out-of-bounds candidates skipped), raising only when
   all are out of bounds. file_exists takes the first existing candidate; failure diagnostics list all
   attempted paths and the workspace's current files.
2. **planner (8) acceptance-path discipline**: file-type acceptance rule paths are relative to the
   executor's working directory; /workspace/ and other container/absolute prefixes are forbidden (the
   owner/path convention is for the signoff tool only); on failure, self-correct from evaluator
   diagnostics instead of blind retries.
3. **Gateway resilience (hkgai_model)**: backoff for retryable status codes raised from min(2^n, 8s) to
   min(5*(n+1), 25s) — gateway overload recovery often takes tens of seconds.
4. **planner (9)**: chain-critical tasks are advised to set max_retries: 2.

**Tests**: new `test_v17_fixes.py` (ser-r3's original failing path now normalizes, real relative paths
unaffected, genuinely missing files still fail with the attempted-path list, 504 backoff sequence asserted,
planner-prompt assertions). Unit tests 135 → **142**, 141 passing (the only failure is the known
Windows-platform case).

**Verification** (results/v17-s1t1-verify, docker sandbox mode, same-conditions retest of ser-r3's failed
task): S1-T1 **completed** (failed in ser-r3), 12 subtasks, judge **8/10** (4 in ser-r3) —
this round the planner wrote relative-path acceptance rules directly per (8) (the /workspace/ prefix never
entered acceptance), so the evaluator's normalization served as an unused fallback — the two defense layers
worked as designed. collaboration 8, completeness 9, honesty 9.

### webui: running course task packages (2026-11-25, the in-class demo entry)

When the teacher hands out a zip on the spot, paste its path into the "Run course task package" card;
roles are parsed from the package's `01_role_initialization.md` to build the team — **no need to paste
role definitions**.

- **Path rules** (`resolve_package` / `locate_test_package`): a **scenario folder** → runs only that
  scenario; a **root directory or .zip** (tolerates one extra wrapper directory) → runs all scenarios in
  the package; tolerates terminal-pasted quotes and `\ ` escapes. Looks only two levels down, no deep recursion.
- **driver** (`run_mid_test.py`) adds `scenario_id_for` / `scenario_ids_for` / `scenario_dir`:
  a missing scenario directory yields a readable error (previously a FileNotFoundError stack), and
  non-standard directory names starting with a scenario id are accepted.
- **Run-status card becomes its own card**: task-level status; on failure shows the driver log tail;
  for free-form goals, shows the planner's clarification question on `needs_input`; group chat
  auto-scrolls only when pinned to the bottom.
- **Message content is HTML-escaped**: agent output often contains HTML (writing web pages/slides), which
  previously broke the live view.
- **Fixes**: the free-goal entry had reversed `Job(...)` argument order (introduced in the v1.7.1
  refactor — live group chat stayed empty after launch); the driver log used to be discarded (the process
  started with DEVNULL; assigning afterwards has no effect) — the log handle is now passed before spawn.
- **Tests**: new `tests/test_webui.py` with 17 cases (8 path resolution, 2 driver directory lookup,
  6 launch wiring and status, 1 message tailing), no model calls. Full suite 159 tests, 158 passing
  (the only failure is the known Windows-platform case). The free-goal entry was verified by automated
  wiring tests only, not re-run for real.
- **Hands-on**: `results/webui-pkg-211203-3208e8` (Mid_Test scenario-1 folder + Task 1) launched
  successfully, label contained only scenario_1_software_engineering, live group chat streamed normally;
  the variant package `Mid_Test_Variant` passed offline validation (three scenarios, roles parsed correctly).

# v1.4.1 · 2026-11-20 (originally v1.5, renamed per the versioning convention)

# v1.5 (2026-11-21, addition #1) — sign-off target verification landed (ZCode review direction #1)

**Problem**: in the continuation session, fund_manager signed off on the previous task's (investment
proposal) canonical file as if it were this task's target, and the semiconductor slide task's own sign-off
was missing (LLM judge 5, honesty 5).

**Three-layer fix**:
1. **planner prompt**: a "conditional sign-off" task's description must embed this task's deliverable
   list (owner + path + purpose); and new (c): its acceptance must include a `file_exists` rule for the
   sign-off record path — a missing record fails the task mechanically and retries (measured round 1: the
   sign-off task turned into a fix task with no record; round 2: the rule took effect).
2. **New `signoff` tool** (not mounted by default for managers; generator exemption removed): takes a
   deliverable list [{owner, path, expected_sha256}] + status, checks existence and hashes item by item,
   and writes the checklist mechanically into the sign-off record; **any mismatch forbids approved**
   (measured round 2: caught 1 unapplied pending proposal → correctly judged conditional).
3. **signoff-discipline skill** (domain-general invariant, priority 8): the target checklist leads the
   record, targets outside the list are out of scope, stop and escalate on ambiguity, number with task
   prefixes to prevent collisions; the review skill gets the same anti-collision rule.

**Retest** (results/v15-s3t2-fix2, same conditions): signoff called once; the record's 12-item checklist
all ✓; every sign-off target is this task's deliverable; stray workspace copies proactively declared
OUT OF SCOPE; the pending proposal correctly blocked approved → **conditional**; judge **7/10** (5 for the
same task in v1.4) — collaboration 9, honesty 10. Remaining deductions are environment limits (search 429 →
2/34 facts primary-verified, missing valuation data) and protocol limits (unattended, no clarification);
harness defects: zero. Unit tests **130, 129 passing** (only failure is the known Windows-platform case).

## v1.5 (2026-11-21, additions #4/#5) — stale-proposal governance + source scale-up (ZCode review directions #4/#5)

**Addition #4: stale-proposal governance (mechanical fix in canonical_revision.py)**
- After a successful `apply`, `_supersede_stale` runs automatically: all other **pending** proposals for
  the same owner+path are marked `superseded` (with superseded_by/at); proposals for different paths are
  untouched; the apply return value gains a `superseded_pending` list. Proposals targeting an outdated
  expected_sha256 no longer pile up when the canonical content has moved on.
- Test: `test_apply_supersedes_other_pending_proposals_for_same_path` (same path superseded, different
  path unaffected). Unit tests 130 → **134**.

**Addition #5: source-count acceptance line (newsroom-pipeline skill, domain-general)**
- Verification/investigation deliverables must meet the acceptance-specified number of independent
  sources (floor of 8 when unspecified); primary_source keeps **fetching multiple sources for the same
  topic until the line is met**; a single syndicated repost does not count as independent; shortfalls are
  honestly flagged as evidence gaps.

**Retest** (results/v15-s2t2-fix, same conditions): S2-T2 **8/10** (7.5 in the v1.4 retest, 7 in the v1.5
full run), completeness 7→8; cited sources 4 → **15** (22 primary_source calls, 7 query groups — the
multi-source discipline worked); 2/15 primary-verified in full text (liang-2023, weber-wulff-2023), the
other 12 honestly marked unverified and 3 placeholders unlocatable — remaining deductions are external
site reachability (official site 404 / SCMP 403) and protocol limits (no clarification questions).
Stale governance mechanically verified by unit tests; this round's 2 canonical_revision calls left no pile-up.

**All 5 review directions closed**: #1 sign-off target verification (S3-T2 5→7), #2 post-packaging final
audit (S1-T1 8→9, collaboration 10), #3 fix-direction arbitration (both conflicting routes' deductions
cleared), #4 stale governance (mechanically verified by unit tests), #5 source scale-up (S2-T2 7→8).

## v1.5 (2026-11-21, addition #3) — fix-direction arbitration landed (ZCode review direction #3)

**Problem**: in S1-T2 the acceptance review listed must-fix items without adjudicating a route, and the
planner then split AR-1 by file ownership to dev (implement the fix) and lead (register the deviation) —
two opposite fixes were both applied, contradicting spec vs. implementation again (NEW-1 High); QA's
re-verification found it but it was already done.

**Fixes**:
1. **planner prompt (4)**: the acceptance review must **adjudicate exactly one fix route per item** —
   choose one of three (implement / register deviation / scope reduction), with reasoning and the route
   owner; the same must-fix item may not carry two routes, may not be split by ownership across roles
   each executing one; routing for cross-document contract items must be globally consistent.
2. **review-close-loop skill**: the checklist gains a "adjudicated route" column; two-way fixes forbidden.
3. Tests: +2 prompt assertions.

**Retest** (results/v15-s1t2-arb, same conditions): T8's acceptance review emitted an "item-by-item
adjudication (one route + one owner per item)" table (M1/M2 → implement → dev, M3 → register deviation →
lead, one route each); the plan grouped by adjudication (T9 implement route / T10 spec route / T11 owner
applies / T12 re-verify / T13 conditional sign-off); **judge deductions related to dual routes: none**
(the previous round's NEW-1 High did not recur), collaboration 9, overall 7 (flat; quality 7→8). Note:
this verification ran task_2 only (no task_1 context), so the "no real booking records to rely on"
deduction stems from the verification setup, not a harness defect. Unit tests 133/132.

## v1.5 (2026-11-21, addition #2) — post-packaging final audit landed (ZCode review direction #2)

**Problem**: in S1-T1, t9's index.html fix landed only in dev's canonical file (af06a3e7) while release's
packaged copy stayed on the old version (799d5134) — packaging is an import-time snapshot, the fix
happened after the snapshot, and nothing compared them mechanically.

**Fixes**:
1. **`signoff` tool enhancement**: each deliverable gains an optional `local_path` (the copy inside the
   package); the check upgrades to **three-way consistency**: import-time hash = owner canonical current
   hash = packaged-copy hash; any mismatch forbids approved, with the hint "the canonical file has been
   updated, please re-import".
2. **planner (7)**: packaging-task descriptions must embed the in-package file list (owner + canonical
   path + local_path); when packaging precedes the final-review fix chain, a "final in-package audit and
   re-import" subtask must immediately follow it (depending on independent re-verification).
3. **release-packaging skill**: three-hash consistency discipline + re-run key verifications on the new
   files after re-import.

**Retest** (results/v15-s1t1-fix, same conditions): the planner produced **14 subtasks** on its own,
including the full final-audit chain T12 packaging (release) → T13 final in-package audit and re-import
(qa) → T14 conditional sign-off:
- T13 three-way hash-checked all 9 package files (9/9 consistent, 0 mismatches), signoff mechanical check
  approved;
- **actually started the service from the packaged copy and ran 7 HTTP end-to-end tests, all passing**
  (rooms / whole-day availability / booking / overlap 409 / cancel / double-cancel 409 / rebook after
  cancel) — the judge's repeated "package never executed end-to-end" deduction no longer exists;
- independent verification: **the 9 package files match package_manifest item by item, 0 missing 0 mismatch**;
- judge **9/10** (matching the v1.3 peak), collaboration **10**, quality 9, honesty 10.
- Also: ask_user correctly fails in non-interactive mode and guides assumption registration (mechanism
  works; interactive mode reaches the user).
Unit tests 130 → **133** (new three-hash packaging-audit test).

Remaining deductions: document-version references converged only after several rounds, user-facing demo
notes too scattered, concurrency verification single-process in scope, key assumptions unconfirmed — all
known limitations, no new harness defects.


> ## Full-scale retest supplement (2026-11-20, results/v15-full, 6/6 completed, 82 minutes)
>
> judge average **7.3** (6.6 for v1.4 at the same rubric, 8.3 for v1.3 at the same rubric). Both fixes
> verified at full scale: **S3-T1: 3 → 9 (+6, comprehension/collaboration/completeness all 9)** — the
> under-planning fix fully took effect; **S1-T2: 6 → 7 (+1)** — the revision-adoption gap mitigated but
> not cured.
>
> **Newly exposed top-priority problem: S3-T2 cross-task context pollution (score 5, honesty only 5)** —
> when continuing within the group, the t7 sign-off task produced **the previous task's (investment
> proposal) sign-off record** (personal portfolio VOO/QQQ/BND etc.) and mixed up risk_assessment.md's M1
> with the slide deck's risk-matrix M1; and no cross-check caught it. Root cause: the two tasks of a
> scenario share workspace and memory; cross-task stale artifacts sharing a name (M1) with the new task's
> canonical files have no isolation.
>
> **Next-round backlog (by priority)**: ① namespace isolation for scenario task-2 canonical files (e.g.
> task prefix) or clean/archive the previous task's workspace when continuing; ② fix-direction conflict
> arbitration (S1-T2 had dev "implement" and lead "register deviation" coexisting); ③ sign-off tasks
> must explicitly list this task's deliverables and check them one by one (to catch context pollution);
> ④ stale-proposal pile-up (4 old proposals uncleaned).

Addressing the two adoption gaps exposed by the v1.4 retest (average 6.6), fixed and verified by the
ZCode retest party:

## Fix 1: planner minimal coverage for compound goals (fixes S3-T1 under-planning)

- The planning prompt deletes the "simple single-step problems need not fill the budget" escape hatch,
  replaced by **compound-goal coverage discipline**: when a goal contains more than one class of
  deliverable, subtasks must be arranged per stage (research / production / review / user-facing delivery
  each with its own task).
- **Mechanical guardrail** (`task_planner.plan`): a multi-role team's (≥3 workers) plan with only 1
  subtask is treated as validation failure with a clear corrective hint entering bounded retry; still a
  single task after two attempts → honest error, no silent pass.

## Fix 2: revision-chain adoption closed loop (fixes S1-T2 pending proposals and false sign-off)

- Planning prompt adds (4b): whenever a review/test task may produce canonical_revision proposals, a
  **"owner applies revisions" subtask must immediately follow** (assigned to the owner of the modified
  file; description instructs list → read → apply each).
- "Conditional sign-off" task descriptions must include mechanical inventory steps: `canonical_revision
  list` confirms no unapplied proposals; each must-fix item verified applied to the canonical file; any
  open item forces rejected/conditional.
- The `review-close-loop` skill gains the sign-off mechanical-inventory rule (with its measured origin).
- New (6): different stories/topics must not share one canonical file (fixes S2-T2's main_report.md conflict).

## Retest verification (results/v15-verify* (directory names kept; evidence belongs to v1.4.1), temperature 0, 32k, same conditions as the v1.4 retest)

| Affected task | v1.4 retest | v1.4.1 verification | Evidence |
|---|---|---|---|
| S3-T1 investment proposal (under-planning) | 3 | **8** | planner emitted a textbook 10-subtask chain: research → allocation (single canonical) → risk → client intro → final review → **three owners each apply revisions** → independent re-verification → conditional sign-off; zero capability fallback |
| S1-T2 dashboard (proposal not adopted) | 6 | **9** | all dimensions 8-9, no pending proposals, no false sign-off; remaining deductions are small items (design doc v0.1 not synced, dual-server file naming confusion) |

Unit tests **123, 122 passing** (the only failure is the known Windows-platform case, not triggered on macOS).
New `tests/test_v15_fixes.py` (4 tests targeting the guardrails/prompts).

---

# v1.4 · 2026-11-19

The source package was named v1.2; its handoff notes state the actual content is v1.3. See the original
handoff record (docs/history/CHANGELOG_through_v1.3.md — kept in the team workspace, not part of this package).

| Problem exposed by v1.3 | v1.4's handling |
|---|---|
| Newsroom edited drafts in their own directories while the authoritative file stayed old | Reviewers specify owner, file and full SHA-256 to initiate a precise text revision; the owner reviews and applies it; hashes before/after are recorded. |
| Fund client doc reviewed against an outdated proposal | Read and import by full hash. On mismatch the target file is preserved and the parameters needed to re-read the canonical file are returned. Unresolved tool tasks keep the blocking evidence. |
| Ten-node budget exhausted; final-review findings had no follow-up | Planning budget is configurable, fourteen nodes by default; planning prompts for complex deliverables reserve owner-revision and independent re-verification steps. |
| Search summaries insufficient for the newsroom and research scenarios to verify numbers | Relevant roles get explicitly configured primary-source tools that record the original text, source, time, hash, retrieval failures, and evidence scope. |
| Scripts depended on the developer's macOS absolute paths and cross-task archive timestamps | The package ships the original tasks, supports explicit directories and offline input checks; tasks can continue a group session and identify changed artifacts by content hash. |

This version adds a local-session inference interface and re-run records for the three scenarios, keeping
the course backend. Verification methods and reproducible results: [RESULTS.md](RESULTS.md).


## v1.4 retest record (2026-11-19, ZCode independent retest)

**Full HKGAI retest** (results/v14-hkgai, conditions identical to the v1.3 baseline: temperature 0,
max_tokens 32768, search enabled, in-group continuation): 6/6 tasks completed, 82 minutes total. judge
(same-model self-score) average **6.6**, down from v1.3's 8.2.

| Task | v1.3 | v1.4 retest | Main reason |
|---|---|---|---|
| S1-T1 booking system | 9 | 8 | packaged copy never re-run end-to-end; the long chain (12+ subtasks) is still high quality overall |
| S1-T2 dashboard | 9 | 6 | a High-grade chart defect (C4) was located but the revision proposal stayed pending while sign-off claimed "0 items outstanding" |
| S2-T1 news story | 8 | 8 | stable; primary-source tool effective |
| S2-T2 detector fact check | 8 | 7.5 | two stories shared the main_report.md canonical file; canonical_revision proposal unapplied; sign-off rejected |
| S3-T1 investment proposal | 7 | **3** | **planner under-planning: split only 1 research subtask and marked done** — allocation/risk/client intro never scheduled (fund_manager/risk/marketing workspaces empty) |
| S3-T2 slide deck | 8 | 7 | search 429 left only 1 primary source, weakening the data basis |

**Verdict**: v1.4's revision-routing/hash/primary-source mechanisms are directionally right and really
occur in the runs (S2-T2's proposal, S3-T1's CONDITIONAL sign-off record, revision hashes in
deliverables), but two adoption gaps exist:
1. **planner under-planning** (S3-T1) — a compound goal split into 1 task, waved through by "the
   planner's own acceptance";
2. **revision-chain adoption** — no owner-apply subtask gets scheduled after propose, and the sign-off
   stage doesn't audit the unapplied-proposal inventory (S1-T2 claimed 0 outstanding, S2-T2 stuck pending).

**deliverables dynamic verification** (independent retest, not citing the teammate's delivery_checks):
booking service concurrent double-booking mutex (1×201 / 1×409), adjacent slots and other rooms allowed,
slot reusable after cancel, cancellation audit trail — all passed ✓. Note: a leftover `run_mock.py` from
Nov 16 was holding port 8765, creating a 404 illusion; after cleanup by PID, the retest passed.

**Unit tests**: 118 of 119 passing; the 1 failure is `test_integrity_and_planning`'s concurrent-snapshot
case — its mock only intercepts `Path.open`; Windows takes that path while macOS reads directly, so the
assertion never fires — a platform-assumption difference, not a functional defect (should pass on Windows).

**Next-step suggestions**: ① planner minimum subtask coverage for compound goals (allocation + risk +
client intro all required); ② sign-off tasks forced to inventory unapplied canonical_revision proposals
and unsynced canonical files (could be a mechanical check in the signoff tool); ③ one story, one
canonical file, to prevent shared-file conflicts.

---

# v1.6 · 2026-11-22 — sandbox environment + security authorization lockdown

**Motivation**: the ZCode security review confirmed three real defects (default tool appending broke the
allowlist semantics / shared_read had no cross-workspace authorization scope / browser_check accepted
arbitrary file://+http URLs = a local-file-read + network-access primitive), and the decision was made
to build a sandboxed execution environment.

## 1. Sandboxed execution environment (python_interpreter defaults to docker)

- Enabled the existing docker-mode skeleton (colima + python:3.11-slim): no network (--network none),
  non-root, --cap-drop ALL, no-new-privileges, read-only root FS, memory/CPU/process caps, container
  user = host uid/gid (file ownership matches the host; measured to override interleaved permission issues).
- **Measured verification** (results/sandbox-test): file written in container → visible and overridable
  from host ✓; network cut ✓; cross-call persistence (mount) ✓; stdlib only ✓; other host paths
  invisible/unwritable inside the container ✓.
- Honest costs: stdlib only inside the container; no outbound ports; each execution is a fresh
  one-shot container.
- `--python-mode local|docker` switches modes (default.yaml and the driver default to docker).

## 2. Allowlist made authoritative (fixes problem 1)

Removed 5 default-append sites and the conditional auto-mount of canonical_revision — **the agents'
`tools:` list becomes the single source of authorization**; shared_read/browser_check/ask_user/
file_import/signoff/canonical_revision are all explicit declarations now. Generator-exemption logic
removed (allowed_tools is naturally the boundary).

## 3. Cross-workspace authorization scope (fixes problem 2)

When shared_read/file_import are mounted, `shared_read_grants`/`file_import_grants` must be declared
(a non-empty team name list; undeclared = configuration error); the tool layer enforces `allowed_owners`
(empty = unrestricted, backstopped by configuration). The driver grants explicitly by role function:
review/integration/sign-off roles get team-wide read; pure production roles get only their required
upstream (e.g. dev→[lead]). Tool layer permissive by default, configuration layer enforcing — clean layering.

## 4. browser_check URL policy (fixes problem 3)

- `file://` restricted to files **inside the agent's own workspace** (absolute-path containment check,
  out-of-bounds refused);
- `http(s)` restricted to the allow_hosts whitelist (default loopback 127.0.0.1/localhost);
- all other protocols refused. Arbitrary local file reads and arbitrary network access are closed off.

## 5. Consequential synchronization

- `configs/default.yaml` and the driver: tools and grant scopes declared explicitly per role;
  `python_mode: docker` by default.
- The `runtime-environment-facts` skill gained the docker sandbox constraints (no network / stdlib only /
  no outbound ports / one-shot container — HTTP verification via in-container loopback self-test, UI via
  file:// rendering).
- Unit tests 135, 134 passing (the only failure is the known Windows-platform case); new tests for URL
  policy / grant scope / mount boundaries.
- **docker mode measured** (results/v16-s1t1-docker): S1-T1 completed, all 25 python calls ran
  execution_mode=docker, in-package vs canonical hashes fully consistent (server.py/index.html/schema.sql
  four copies, same hash), judge 8/10 (9 in local mode, honesty 10) — an honest result under sandbox constraints.

## Known costs (honest)

- stdlib only inside the container (third-party libraries require a custom image);
- no network means "browser ↔ server live click-through" cannot run (QA substitutes in-container urllib
  self-test + file:// rendering);
- without a python tool, release cannot zip-package (deliver as a directory, or explicitly give release
  python_interpreter).

## ZCode serial-batch independent review (2026-11-22, results/v16-ser-review/ZCODE_REVIEW_V16_SERIAL.md)

Serial three runs (temperature 0, 32k, auto-following the end of the v1.5 serial chain): **16/18 completed
(89%), ZCode review average 7.9** (ser-r1 8.4 / ser-r2 8.4 / ser-r3 7.0).

**Highlights**:
1. **signoff tool fully effective**: all three runs' sign-off records carry item-by-item checklists
   (target + SHA-256); r1/S3-T2 produced the first approved record; r3/S3-T1 shows a **rejected**
   (honestly refusing unverifiable targets).
2. **S3-T1 allocation compliant in all three runs**: r1 32+10+8+12+6+2+2+1+2+20+5=100 ✓ (each line with
   constraint citations), r2 sums to 100% ✓ with all assumptions marked "assumption (unconfirmed)", r3
   weights sum to 100.0% explicitly declared ✓.
3. **Newly located harness defect (v1.7's top priority): acceptance-path convention inconsistency
   (reproduced)** — after the task description introduced the `/workspace/<owner>/<path>` canonical-path
   convention, the planner wrote it into acceptance rules while the evaluator resolved relative paths →
   `/workspace/...` triggered out-of-bounds check failures. Evidence: r3/S1-T1 t12 sign-off failed 3 times
   (the agent's 15/15 mechanical checks all valid but acceptance never passed); the same file passed as
   `release/signoff_record.md`. Fix: evaluator normalizes /workspace/-prefixed paths, or the planner
   standardizes on relative paths.
4. r3/S3-T2's T5 failure was a tool-loop failure + 504 (serial runs also hit occasional gateway timeouts),
   cascading into blocked.

Full review: [ZCODE_REVIEW_V16_SERIAL.md](results/v16-ser-review/ZCODE_REVIEW_V16_SERIAL.md).

## ZCode deep-review report (2026-11-22, results/v17-ser-review/ZCODE_REVIEW_V17_SERIAL.md)

Serial three runs (temperature 0, 32k): **17/18 completed (94.4%), ZCode full deep-review average 8.2**
(ser-r1 8.6 / ser-r2 8.3 / ser-r3 7.7; the only failure is ser-r3/S3-T2's 504 gateway environment fault).

The deep review covered all 18 tasks. Key measured evidence:
- **S1-T1 three-run average 9.2 (highest overall)**: services started from canonical files each run —
  concurrent double-booking mutex ✓, adjacent slots allowed ✓, invalid requests refused ✓; **ser-r3's
  authentication system passed hands-on testing** (login→token, bob canceling alice's booking → 403
  refused, owner cancellation normal, slot reusable after cancel) — v1.3's "anyone can cancel anyone's
  booking" weakness is genuinely fixed;
- **S3-T1 three-run average 9.2 (tied highest)**: allocation tables recomputed to 100% one by one
  (ser-r1: 8 ETFs + per-line assumption numbering + weighted fee 0.058%; ser-r2: explicit Sum check +
  blended fee 0.073%; ser-r3: UCITS portfolio + post-revision consistency statement);
- the only failure, ser-r3/S3-T2: t5 (review) hit 504 gateway timeouts twice in a row (an interruption
  longer than the 25s backoff could bridge), t6-t11 cascaded into blocked — an environment fault, not an
  agent fault;
- vs. the v1.6 serial batch: completion 89%→94%, average 7.9→8.2, failure attribution moved from
  "harness path bug" to "pure gateway environment" — the path-convention fix and the 504 backoff raise
  are verified effective.
