"""Offline replay of the archived S3-T1 A-02 propagation defect.

Copies historical artifacts into a new isolated run, has risk propose exact
changes and marketing apply each with SHA-256 checks, then verifies textual
consistency. No model/API call, investment reassessment, or release sign-off.
The original artifacts and their refused sign-off are never edited.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evoagentx.config import Config  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(result):
    if not result.success:
        raise RuntimeError(result.error)
    return result.result


def replay(source: Path, output: Path) -> dict:
    source, output = source.resolve(), output.resolve()
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("Replay output must be disjoint from the preserved historical source")
    proposal_source = source / "fund_manager" / "investment_proposal.md"
    client_source = source / "marketing" / "client_intro.md"
    signoff_source = source / "risk" / "final_signoff.md"
    for path in (proposal_source, client_source, signoff_source):
        if not path.is_file():
            raise FileNotFoundError(path)
    historical_hashes = {p.relative_to(source).as_posix(): sha256(p)
                         for p in sorted(source.rglob("*")) if p.is_file()}
    original_client = client_source.read_bytes().decode("utf-8")
    signoff = signoff_source.read_bytes().decode("utf-8")
    if "SIGN-OFF REFUSED" not in signoff or "A-02" not in signoff:
        raise ValueError("Expected preserved A-02 refusal is absent; do not infer a historical outcome")

    output.mkdir(parents=True, exist_ok=True)
    run = output / "a02_replay_runs" / uuid4().hex
    cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(run / "runtime"),
                 memory_enabled=False, agents=[
                     {"name": role, "role": role, "tools": ["file_tool"]}
                     for role in ("fund_manager", "research", "risk", "marketing")])
    cfg._root = ROOT
    agents = {a.name: a for a in cfg.build_agents()}
    tools = {name: {t.name: t for t in a.tools} for name, a in agents.items()}
    # Initial seed copies preserve the actual archived bytes, not rewritten or
    # synthesized stand-ins. All subsequent edits use the revision route.
    proposal = agents["fund_manager"].workspace.root / "investment_proposal.md"
    client = agents["marketing"].workspace.root / "client_intro.md"
    proposal.write_bytes(proposal_source.read_bytes())
    client.write_bytes(client_source.read_bytes())
    (agents["risk"].workspace.root / "historical_final_signoff.md").write_bytes(signoff_source.read_bytes())
    actions = []

    def call(role, tool, **arguments):
        result = tools[role][tool](**arguments)
        actions.append({"role": role, "tool": tool, "arguments": arguments,
                        "success": result.success, "result": result.result, "error": result.error})
        return checked(result)

    canonical = call("risk", "shared_read", mode="read", agent="fund_manager",
                     path="investment_proposal.md", expected_sha256=sha256(proposal_source))
    current = call("risk", "shared_read", mode="read", agent="marketing", path="client_intro.md",
                   expected_sha256=sha256(client_source))
    if canonical.get("truncated") or current.get("truncated"):
        raise ValueError("Replay requires complete original texts")
    if "**~5.3% to 7.4%**" not in canonical["content"] or "**5.34–7.39%**" not in canonical["content"]:
        raise ValueError("Archived proposal no longer contains the documented A-02 corrected values")
    if "**5.5% to 7.5% a year**" not in current["content"]:
        raise ValueError("Archived client text no longer reproduces the A-02 defect")

    a02_rows = re.findall(r"^\| \*\*A-02 \(Low\)\*\*.*$", original_client, re.M)
    recheck_rows = re.findall(r"^\*\*Number re-check against .*?$", original_client, re.M)
    if len(a02_rows) != 1 or len(recheck_rows) != 1:
        raise ValueError("Expected unique A-02 appendix row and old verification statement")
    source_hash = canonical["sha256"]
    edits = [
        ("client_section_4", "**5.5% to 7.5% a year**", "**5.3% to 7.4% a year**"),
        ("appendix_a02_disposition", a02_rows[0],
         "| **A-02 (Low)** | **Updated in this client file.** Section 4 now uses the proposal's "
         "corrected **5.3–7.4%** net annual return range, derived there from **5.34–7.39%**. "
         "The former plan-only handoff and no-change conclusion are superseded. Risk proposed "
         "this propagation repair and Marketing applied it to this canonical file. | §4; this revision log |"),
        ("appendix_verification_basis", recheck_rows[0],
         f"**A-02 consistency re-check against `investment_proposal.md` (SHA-256 `{source_hash}`):** "
         "Section 4's **5.3–7.4%** net annual return range now matches the proposal's §3.1; "
         "the stated central figure of about **6.5%** is unchanged. This offline replay checks "
         "only the propagation of A-02 and corrects this appendix's stale source-version claim. "
         "It does not revalidate the other investment, tax, risk or allocation figures and does "
         "not issue a release sign-off. The archived **SIGN-OFF REFUSED** remains unchanged."),
        ("appendix_heading", "## Revision Log (v1 → v2)",
         "## Revision Log (v1 → v2 with A-02 consistency repair)"),
    ]
    revisions = []
    expected_text = original_client
    for scope, old, new in edits:
        expected_text = expected_text.replace(old, new, 1)
        pending = call("risk", "canonical_revision", mode="propose", owner="marketing",
                       path="client_intro.md", expected_sha256=current["sha256"], old=old, new=new,
                       reason=f"A-02 consistency repair: {scope}; source proposal SHA-256 {source_hash}")
        if sha256(client) != current["sha256"]:
            raise AssertionError("A proposal must not change the owner's file")
        call("marketing", "canonical_revision", mode="read", revision_id=pending["revision_id"])
        applied = call("marketing", "canonical_revision", mode="apply", revision_id=pending["revision_id"])
        revisions.append({"scope": scope, **applied})
        current = call("risk", "shared_read", mode="read", agent="marketing", path="client_intro.md",
                       expected_sha256=applied["after_sha256"])

    final_text = current["content"]
    final_section4 = final_text.split("## 4. What you might earn", 1)[1].split("## 5.", 1)[0]
    final_body, final_appendix = final_text.split("## Revision Log", 1)
    original_body = original_client.split("## Revision Log", 1)[0]
    source_after = {p.relative_to(source).as_posix(): sha256(p)
                    for p in sorted(source.rglob("*")) if p.is_file()}
    checks = {
        "archived_defect_reproduced": "**5.5% to 7.5% a year**" in original_client,
        "headline_matches_proposal": "**5.3% to 7.4% a year**" in final_section4,
        "old_headline_removed": "5.5" not in final_text and "7.5" not in final_text,
        "appendix_points_to_current_proposal_sha256": source_hash in final_appendix,
        "old_proposal_basis_removed": "663ee4990c32" not in final_appendix,
        "only_declared_text_spans_changed": final_text == expected_text,
        "client_body_other_than_a02_unchanged": final_body == original_body.replace(edits[0][1], edits[0][2], 1),
        "proposal_copy_unchanged": sha256(proposal) == historical_hashes["fund_manager/investment_proposal.md"],
        "all_historical_artifacts_unchanged": historical_hashes == source_after,
        "historical_refused_signoff_unchanged": sha256(signoff_source) == historical_hashes["risk/final_signoff.md"],
        "role_isolation_preserved": not (agents["risk"].workspace.root / "client_intro.md").exists(),
        "all_changes_proposed_by_risk_applied_by_marketing": all(
            r["proposed_by"] == "risk" and r["applied_by"] == "marketing" and r["status"] == "applied"
            for r in revisions),
    }
    if not all(checks.values()):
        raise AssertionError(f"A-02 replay checks failed: {checks}")
    corrected = output / "client_intro_a02_revised.md"
    corrected.write_bytes(client.read_bytes())
    transcript = run / "tool_actions.json"
    transcript.write_text(json.dumps(actions, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {
        "case": "S3-T1 A-02", "status": "consistency_repaired", "kind": "deterministic_offline_tool_replay",
        "created_at": datetime.now(timezone.utc).isoformat(), "model_calls": 0,
        "scope": "Only headline return propagation and stale appendix claims; no investment revalidation",
        "release_signoff": "not_issued", "historical_signoff": "SIGN-OFF REFUSED",
        "source_root": str(source), "source_hashes_before": historical_hashes, "source_hashes_after": source_after,
        "isolated_run": str(run), "tool_actions": str(transcript), "checks": checks, "revisions": revisions,
        "corrected_client": {"path": str(corrected), "sha256": sha256(corrected),
                             "canonical_owner": "marketing", "canonical_path": str(client)},
    }
    (output / "a02_replay.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path,
                        default=ROOT / "results/v12-full-v2/scenario_3_securities_fund/artifacts/task_1")
    parser.add_argument("--output", type=Path, default=ROOT / "results/v14")
    args = parser.parse_args()
    report = replay(args.source, args.output)
    print(json.dumps({"case": report["case"], "status": report["status"],
                      "checks": report["checks"], "release_signoff": report["release_signoff"],
                      "report": str(args.output.resolve() / "a02_replay.json")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
