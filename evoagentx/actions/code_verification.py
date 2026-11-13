from __future__ import annotations

import ast
import secrets
import tempfile
from pathlib import Path
from typing import Literal

from .action import Action, ActionInput, ActionOutput
from ..tools.interpreter_python import PythonInterpreter


class CodeVerificationInput(ActionInput):
    code: str
    tests: str
    timeout: float = 10


class CodeVerification(Action):
    """Run supplied acceptance tests against code; tests must come from the assessor.

    This does not invent a correctness oracle. Local execution is for trusted
    course code; choose Docker for generated/untrusted programs.
    """

    name: str = "code_verification"
    workspace: Path = Path("workspaces/verification")
    execution_mode: Literal["local", "docker"] = "local"

    def execute(self, inputs: ActionInput) -> ActionOutput:
        code = getattr(inputs, "code", "")
        tests = getattr(inputs, "tests", "")
        try:
            ast.parse(code)
            test_tree = ast.parse(tests)
            if not tests.strip():
                raise ValueError("Acceptance tests are required; syntax alone does not prove correctness")
            uses_unittest = any(isinstance(node, ast.ClassDef) for node in test_tree.body)
            has_assertions = any(isinstance(node, ast.Assert) for node in test_tree.body)
            if not uses_unittest and not has_assertions:
                raise ValueError("Supply assertions or unittest.TestCase tests")
            # A non-main module prevents the common unittest.main() guard from
            # exiting before we can check that tests were actually discovered.
            completion_marker = "__VERIFICATION_COMPLETED_" + secrets.token_hex(32)
            harness = (
                "import unittest as _ut, sys as _sys, types as _types\n"
                "_module = _types.ModuleType('_acceptance')\n"
                "_sys.modules['_acceptance'] = _module\n"
                f"exec(compile({code!r}, '<generated>', 'exec'), _module.__dict__)\n"
                f"exec(compile({tests!r}, '<acceptance>', 'exec'), _module.__dict__)\n"
                "_suite = _ut.defaultTestLoader.loadTestsFromModule(_module)\n"
                f"if _suite.countTestCases() == 0 and not {has_assertions!r}: raise RuntimeError('No unittest cases discovered')\n"
                "if _suite.countTestCases():\n"
                "    _result = _ut.TextTestRunner(verbosity=2).run(_suite)\n"
                "    if not _result.wasSuccessful(): _sys.exit(1)\n"
                f"print({completion_marker!r}, flush=True)\n"
            )
            self.workspace.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="verification-", dir=self.workspace) as tmp:
                tool = PythonInterpreter(workspace=Path(tmp), execution_mode=self.execution_mode)
                result = tool(code=harness, timeout=getattr(inputs, "timeout", 10))
            details = dict(result.result) if isinstance(result.result, dict) else {}
            output_lines = str(details.get("output", "")).splitlines()
            completed = result.success and completion_marker in output_lines
            details["tests_completed"] = completed
            details["output"] = "\n".join(line for line in output_lines if line != completion_marker)
            error = result.error
            if result.success and not completed:
                error = "Acceptance tests did not reach completion; exit code 0 alone is insufficient"
            return ActionOutput(success=completed, result=details, error=error)
        except (SyntaxError, ValueError, OSError) as exc:
            return ActionOutput(success=False, error=str(exc))
