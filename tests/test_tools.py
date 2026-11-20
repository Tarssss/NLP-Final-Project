from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evoagentx.actions.code_extraction import CodeExtraction, CodeExtractionInput
from evoagentx.actions.code_verification import CodeVerification, CodeVerificationInput
from evoagentx.hitl.approval_manager import ApprovalManager
from evoagentx.hitl.hitl import HumanInTheLoop
from evoagentx.tools.file_tool import FileTool
from evoagentx.tools.git_tool import GitTool
from evoagentx.tools.interpreter_python import PythonInterpreter
from evoagentx.tools.search_base import SearchTool
from evoagentx.utils.workspace import AgentWorkspace


class ToolsTests(unittest.TestCase):
    def test_path_boundary_and_explicit_artifact_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = AgentWorkspace(root=Path(tmp) / "agent")
            right = AgentWorkspace(root=Path(tmp) / "agent-evil")
            left.write_text("notes.md", "private")
            with self.assertRaises(Exception):
                left.resolve("../agent-evil/stolen.md")
            left.export_text("notes.md", right, "shared.md")
            self.assertEqual(right.read_text("shared.md"), "private")
            self.assertFalse(FileTool(workspace=left.root)(mode="read", path="../agent-evil/shared.md").success)

    def test_file_update_and_invalid_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            tool = FileTool(workspace=Path(tmp))
            self.assertTrue(tool(mode="write", path="hello.txt", content="one two").success)
            self.assertTrue(tool(mode="update", path="hello.txt", old="two", new="three").success)
            self.assertEqual(tool(mode="read", path="hello.txt").result, "one three")
            self.assertFalse(tool(mode="update", path="hello.txt", old="", new="x").success)
            self.assertFalse(tool(mode="read", path="hello.txt", bogus=True).success)

    def test_python_failure_timeout_and_output_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            tool = PythonInterpreter(workspace=Path(tmp), output_limit=100)
            self.assertFalse(tool(code="raise RuntimeError('expected')").success)
            noisy = tool(code="print('x' * 1000)")
            self.assertTrue(noisy.success)
            self.assertTrue(noisy.result["truncated"])
            self.assertEqual(len(noisy.result["output"]), 100)
            timed = tool(code="import time; time.sleep(10)", timeout=0.2)
            self.assertFalse(timed.success)
            self.assertTrue(timed.result["timed_out"])

    def test_search_parses_real_backend_formats_without_network(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return None
            def read(self, _): return json.dumps({"query": {"search": [{"title": "NLP", "snippet": "<span>language</span> &amp; text"}]}}).encode()
        with patch("evoagentx.tools.search_base.urlopen", return_value=Response()):
            result = SearchTool()(query="NLP", limit=2)
        self.assertTrue(result.success)
        self.assertEqual(result.result[0]["snippet"], "language & text")
        self.assertEqual(result.result[0]["url"], "https://en.wikipedia.org/wiki/NLP")
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(SearchTool(backend="brave")(query="NLP").success)

    @unittest.skipUnless(shutil.which("git"), "Git is not installed")
    def test_git_repository_boundary_and_explicit_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
            (root / "answer.txt").write_text("42", encoding="utf-8")
            tool = GitTool(workspace=root)
            self.assertFalse(tool(command="add", paths=["../outside"]).success)
            self.assertTrue(tool(command="add", paths=["answer.txt"]).success)
            self.assertTrue(tool(command="commit", message="Temporary test artifact").success)
            self.assertEqual(tool(command="status").result["output"], "")
            child = root / "child"
            child.mkdir()
            self.assertFalse(GitTool(workspace=child)(command="status").success)
            self.assertFalse(tool(command="push", remote="--force").success)

    def test_approval_audit_and_numbered_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            audit = Path(tmp) / "approvals.jsonl"
            manager = ApprovalManager(audit_path=audit)
            action = GitTool().approval_action({"command": "push"})
            self.assertTrue(manager.require_approval(action))
            self.assertTrue(manager.require_approval("git.commit"))
            self.assertFalse(manager.require_approval("file_tool.read"))
            manager.record(action, False, "coder", {"reason": "test denial"})
            self.assertFalse(json.loads(audit.read_text(encoding="utf-8"))["approved"])
            self.assertEqual(HumanInTheLoop(responses=["2"]).ask("Proceed?", ["approve", "deny"]), "deny")

    def test_code_extraction_and_assessor_tests(self):
        response = "Explanation\n```python\ndef add(a, b):\n    return a + b\n```\n"
        extracted = CodeExtraction()(CodeExtractionInput(text=response))
        self.assertTrue(extracted.success)
        with tempfile.TemporaryDirectory() as tmp:
            verifier = CodeVerification(workspace=Path(tmp))
            code = extracted.result["code"]
            self.assertTrue(verifier(CodeVerificationInput(code=code, tests="assert add(2, 3) == 5")).success)
            self.assertFalse(verifier(CodeVerificationInput(code=code, tests="assert add(2, 3) == 6")).success)
            self.assertFalse(verifier(CodeVerificationInput(code=code, tests="")).success)
            empty_suite = "import unittest\nclass Empty(unittest.TestCase): pass\nif __name__ == '__main__': unittest.main()"
            self.assertFalse(verifier(CodeVerificationInput(code=code, tests=empty_suite)).success)
            suite = "import unittest\nclass Addition(unittest.TestCase):\n    def test_add(self): self.assertEqual(add(2, 3), 5)"
            self.assertTrue(verifier(CodeVerificationInput(code=code, tests=suite)).success)
            premature = verifier(CodeVerificationInput(code="raise SystemExit(0)", tests="assert False"))
            self.assertFalse(premature.success)
            self.assertFalse(premature.result["tests_completed"])
            early_test_exit = verifier(CodeVerificationInput(code=code, tests="raise SystemExit(0)\nassert False"))
            self.assertFalse(early_test_exit.success)


if __name__ == "__main__":
    unittest.main()
