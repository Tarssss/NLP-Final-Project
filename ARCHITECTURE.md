# System architecture

> **Currency note (v1.7.1)**: this document was written at v1.4 and the core orchestration it describes is unchanged. Two details have since evolved (see CHANGELOG v1.6/v1.7): **(a)** the tool surface is now about twenty role-whitelisted tools — including signoff, canonical_revision, shared_read/file_import with explicit grants, ask_user and browser_check — instead of the early file/Python/search/git set; **(b)** python_interpreter now **defaults to a Docker sandbox** (no network, non-root, read-only filesystem, resource caps) and is exercised in-environment, rather than being an untested optional backend. Annotations marked *[v1.7.1]* are added inline below.

```text
CLI -> Config -> TaskPlanner -> validated DAG
                              |
                 AgentManager / TopologicalSorter
                 ThreadPoolExecutor / retry / reassign
                   |             |             |
                researcher    executor      reviewer
                 memory        memory        memory
                 workspace     workspace     workspace
                   +--------- explicit outputs --------+
                              |
            ActionAgent -> allowlisted Tools -> HITL gate
                              |
               Evaluator -> verified reflection -> JSONL
                              |
         Benchmark -> external case acceptance -> completion rate
```

Task fields are `id/title/role/description/depends_on`, optionally `capabilities/max_retries/acceptance`. The dependency graph is validated with the standard-library `graphlib`; independent tasks run on a thread pool. A worker runs at most one task at a time, so tool events and personal memory never interleave. On failure the manager first reassigns to another matching available worker, with bounded retries; once exhausted, dependent tasks are blocked.

Every attempt retains its output, elapsed time, errors, evaluation, tool calls, and working directory; task results retain the explicit dependency inputs. Model HTTP requests, Python execution, and tool loops are all bounded. A thread pool cannot forcibly terminate an arbitrary custom Python agent, so extended agents must honor the timeout contract as well.

`execution_success` means all tasks finished during the run; `success=None` means independent acceptance is missing; `success=True` means task-level checks passed. Course completion is computed by the Benchmark from external `case.acceptance`; the planner's own simple rules must never be treated as the course standard.

## Module map

| Module | Files | Implementation |
|---|---|---|
| Planning & dispatch | `agents/task_planner.py`, `agent_manager.py` | DAG, parallelism, retries, capability matching, clarification |
| Execution | `agents/agent.py`, `action_agent.py` | personal memory, tool allowlist, bounded loops |
| Tools | `tools/` | *[v1.7.1]* ~20 role-whitelisted tools: files, Python (Docker sandbox by default), Wikipedia/Brave search, git, shared_read/file_import (grants + SHA-256), signoff, canonical_revision, browser_check, ask_user, primary_source, artifact_integrity, session_mailbox |
| Communication & approval | `communication/`, `hitl/` | thread-safe messaging, session isolation, JSONL, approval audit |
| Memory & RAG | `memory/`, `rag/` | TF-IDF, character chunking, versioned reflection |
| Persistence | `storages/` | JSONL, JSON index, SQLite WAL/migrations |
| Acceptance | `evaluators/`, `benchmark/` | structured rules, external datasets, failure attribution |
| Code actions | `actions/` | planner reuse, code extraction, trusted tests, text actions |

## Design boundaries

1. The project keeps the given skeleton and reuses graphlib, thread pools, SQLite, scikit-learn, Pydantic, and httpx; topological algorithms and vector math are not reimplemented.
2. The original `vectore_stores` directory spelling is preserved for import compatibility.
3. Local working directories are logically isolated; the file tool performs path checks, and local Python execution is not strong isolation. *[v1.7.1]* Docker execution is no longer merely optional: it is the tested default for python_interpreter (no network, non-root, read-only root filesystem, resource caps; see CHANGELOG v1.6).
4. There is no UI, and Debate — explicitly excluded by the original architecture — is not implemented. Secrets, the course's closed task set, team identity, and prior contributions are never fabricated by the code.
5. Reflections are traceable experience entries generated from check results; no claim is made that self-evolution gains have been measured.
