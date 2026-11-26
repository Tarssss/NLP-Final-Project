# Multi-Agent Collaboration System — 5-Minute Presentation Script

**5 minutes (about 700 words) · 7 slides · Timing per slide below; if short on time, compress the Reflection examples first.**

---

**Slide 1 (0:00–0:15)**

Hi everyone. First, I will give a brief introduction to our system: a planner breaks a goal into a dependency graph, and role-specialized agents — developer, QA engineer, release manager — execute it through a shared group chat, each in an isolated workspace. Let me go straight to how it works and what it produced.

**Slide 2 — Method: architecture (0:15–1:15)**

Three layers. First, orchestration: a planner agent turns a goal into a directed acyclic graph of subtasks — each with a role, acceptance criteria, and dependencies — and a manager dispatches them to role-matched workers over a message bus, retrying failures with bounded backoff. Second, the work environment: every agent gets an isolated workspace. Nothing is shared implicitly — cross-agent reads go through a scoped read tool with explicit owner grants, and any change to another agent's canonical file goes through a two-phase protocol: a reviewer proposes a bounded diff against the file's current SHA-256, and only the file's owner can apply it. Third, verification: acceptance rules are checked mechanically against the workspace — file existence, hash matching, unit tests — and the evaluator is deliberately independent of the agents' own success claims.

**Slide 3 — Method: skills, tools, sandbox (1:15–2:15)**

Two additions made the biggest difference. One: fourteen role-scoped skills — SOPs injected into each agent's prompt — written as domain-general invariants, citing incidents only as rationale. Two: the tool surface — about twenty tools with hard boundaries: grants-scoped cross-workspace reads, two-phase owner-applied revisions, a sign-off tool with mechanical checklists, a real-Chromium render tool. And the sandbox: agent-written Python runs in Docker by default — no network, non-root, dropped capabilities, read-only filesystem, memory and CPU caps. Real work, inside the fence.

**Slide 4 — Mid-test results (2:15–3:15)**

Our benchmark: three scenarios — software engineering, a newsroom, an investment fund — each with two sequential tasks and four roles. A task counts as completed only when every subtask finished and every mechanical acceptance check passed.

The headline is a curve. Our first full run completed one task out of six. After fixing what it exposed, five out of six — then a parallel batch reached sixteen out of eighteen, a serial batch sixteen out of eighteen with two perfect runs. When the sandbox introduced a new bug, one run fell back — and once the root cause was fixed, that task completed again. Every "completed" is anchored mechanically: nine out of nine package files hash-matched their canonical sources, the allocation recomputed to exactly one hundred percent, and the booking mutex held under concurrent clients — one accepted, one correctly rejected.

**Slide 5 — In-class test: the outputs (3:15–4:15)**

Here are three real outputs, all produced end-to-end by the agent team.

The booking system — live UI in a real browser, with conflict and success states; under concurrent clients the mutex held: one booking accepted, one correctly rejected. The usage dashboard — KPI cards and charts rendered in real Chromium by QA. And the semiconductor deck — every page carries evidence tags, and it ships with a conditional sign-off: the gates say which facts are still unverified before client use. Every screenshot here is a real render captured during verification, not a mock.

**Slide 6 — Reflection (4:15–5:00)**

What worked: mechanical enforcement beats prose — diagnostics ended our blind retries; rules written as invariants carried gains to tasks we never touched; and the system stayed honest under pressure.

What did not: process prosperity — beautiful checklists while the deliverable didn't converge; cross-task contamination — one sign-off signed the previous task's proposal; planner variance and environment walls — one-task plans, rate-limited search, paywalls.

What we learned: evaluation must be independent of generation; fix classes, not instances; and budget the tail of every plan — that's where the failures clustered.

---

**Total: ~700 words · Slide 9 of the 10-minute version is merged into Slide 6; Slide 5 uses real output screenshots from the runs.**
