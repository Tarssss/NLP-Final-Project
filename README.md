# NLP Final Project (code baseline v1.7.1)

A multi-agent collaboration system (EvoAgentX-style skeleton) together with full run records for the course Mid_Test: three scenarios (software engineering / newsroom / securities fund), each staffed by a four-role team (lead / dev / qa / release) that completes Task 1 first and then handles Task 2 in the same session and workspace. For the version lineage and per-round changes see [CHANGELOG.md](CHANGELOG.md) (v1.3 → v1.7.1).

## System highlights

- **Orchestration**: TaskPlanner (LLM emits a JSON dependency graph, validated with `graphlib`) → AgentManager (topological dispatch, role matching, bounded retries) → ActionAgent (ReAct tool loop). See [ARCHITECTURE.md](ARCHITECTURE.md).
- **Isolation and authorization**: every role gets its own workspace; cross-workspace reads require explicit grants (shared_read / file_import, owner allowlist + hash); changes to another agent's canonical file go through a two-phase revision protocol (canonical_revision proposes against the current SHA-256, only the owner can apply).
- **Tool boundaries**: about 20 tools mounted under hard per-role allowlists — signoff (mechanical deliverable checklist, mismatches forbid `approved`), python_interpreter (Docker sandbox by default: no network, non-root, read-only filesystem, resource caps), browser_check (file:// restricted to the agent's own workspace, http restricted to a loopback allowlist), ask_user (HITL), and more.
- **Skill injection**: 16 domain-general SOPs under configs/skills/, matched by role/capability and injected into prompts.
- **Mechanical acceptance**: the evaluator is independent of the agents' own claims and checks file existence, content, hashes, and unit tests; failures return diagnostics for the next retry.

## Directory map

| Directory | Contents |
|---|---|
| `evoagentx/` | framework code (agents / tools / evaluators / skills / models etc.) |
| `configs/` | team and skill configuration (default.yaml, configs/skills/) |
| `scripts/` | test driver run_mid_test.py and helper scripts |
| `tests/` | unit and integration tests |
| `webui.py` | local console (dashboard + launch + live group-chat view) |
| `deliverables/` | real agent outputs (the six task deliverables, see RESULTS.md) |
| `results/` | full run records and evidence (per-batch overall/scenario summaries + review reports + verification runs), see RESULTS.md |
| `Mid_Test/` | original course test package (README is the original protocol) |

## Running locally

From the project root, inside a Python 3.11 virtual environment:

```console
uv venv --python 3.11 .venv
uv pip install -r requirements.txt --python .venv/bin/python
uv pip install playwright --python .venv/bin/python
.venv/bin/python -m playwright install chromium
cp .env.example .env    # fill in HKGAI_API_KEY (provided separately with the submission; not included in this package)
```

Sandboxed execution (python_interpreter defaults to docker mode) additionally requires `colima start && docker pull python:3.11-slim`; without Docker, pass `--python-mode local` to the driver.

Three entry points:

```console
# 1) Free-form goal (general three-agent team)
.venv/bin/python main.py run "<goal>" --output out.json

# 2) Course task package (roles are parsed from 01_role_initialization.md automatically)
.venv/bin/python scripts/run_mid_test.py --mid-test-dir <package root> \
    --scenarios scenario_1_software_engineering --tasks task_1
#   Single-task packages run directly: only tasks whose files actually exist are
#   executed (bare 02_task.md is accepted too); --check-inputs validates the
#   package structure and task text offline.

# 3) Local console (browser UI, includes single-task-package support)
.venv/bin/python webui.py --port 8766    # → http://127.0.0.1:8766
```

Tests:

```console
.venv/bin/python -m unittest discover -s tests
```

## Documents and integrity

- [CHANGELOG.md](CHANGELOG.md): full version lineage (each round's exposed problems → fixes → retest evidence).
- [TESTING_STANDARD.md](TESTING_STANDARD.md): the testing standard in effect since v1.5 (three-process parallel protocol etc.).
- [RESULTS.md](RESULTS.md): completion-rate curve and evidence index.
- `submission_manifest.json`: per-file SHA-256 list of the whole package (excluding itself), for integrity checking on receipt.
- The Chinese project report (PDF/Markdown) is submitted separately with this assignment and is not part of the code package.
