import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from evoagentx.agents.agent_manager import AgentManager
from evoagentx.models.session_mailbox import SessionMailbox
from scripts.run_mid_test import archive_artifacts, archive_manifest, workspace_digests
from tests.test_orchestration import FixedPlanner, Worker, task


class MidTestProtocol(unittest.TestCase):
    def test_continuation_retains_public_history_without_leaking_private_messages_to_planner(self):
        class RecordingPlanner(FixedPlanner):
            seen: list[str] = []

            def plan(self, goal, max_tasks=14):
                self.seen.append(goal)
                return self.tasks

        team = AgentManager(agents=[Worker(name="dev", role="coder", respond=lambda _: "created booking.html")])
        planner = RecordingPlanner(tasks=[task("build")])
        team.run_goal("Build a booking app", planner)
        first_session = team.session.session_id
        team.session.direct_message("dev", "human", "private-note")
        followup = team.run_goal("Extend it", planner, continue_session=True)
        self.assertEqual(team.session.session_id, first_session)
        self.assertIn("created booking.html", planner.seen[-1])
        self.assertNotIn("private-note", planner.seen[-1])
        self.assertEqual(followup["goal"], "Extend it")
        team.run_goal("New scenario", planner)
        self.assertNotEqual(team.session.session_id, first_session)

    def test_archive_uses_content_and_records_failed_import_distinctly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = root / "worker"
            workspace.mkdir()
            report = workspace / "report.md"
            report.write_bytes(b"old")
            (workspace / "unchanged.md").write_bytes(b"same")
            team = SimpleNamespace(agents=[SimpleNamespace(name="editor", workspace=SimpleNamespace(root=workspace))])
            before = workspace_digests(team)
            report.write_bytes(b"new")
            os.utime(report, (1, 1))
            dest = root / "archive"
            archive_artifacts(team, dest, before)
            self.assertEqual((dest / "editor/report.md").read_bytes(), b"new")
            self.assertFalse((dest / "editor/unchanged.md").exists())
            result = {"results": [{"agent": "editor", "task": {"id": "edit"}, "status": "completed",
                      "attempts": [{"agent": "editor", "tool_events": [{"tool": "file_import", "args": {},
                      "result": {"success": False, "result": {"error_code": "canonical_hash_mismatch"}}}]}]}]}
            archive_manifest(team, dest, result)
            event = json.loads((dest / "MANIFEST.json").read_text(encoding="utf-8"))["imports"][0]
            self.assertFalse(event["success"])
            self.assertIsNone(event["sha256"])

    def test_mailbox_transports_actual_messages_and_tool_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = Path(tmp)
            model = SessionMailbox(tmp)
            answer = []
            thread = threading.Thread(target=lambda: answer.append(model.generate([{"role":"user","content":"test"}])))
            thread.start()
            import time
            for _ in range(100):
                requests = list(box.glob("*.request.json"))
                if requests:
                    break
                time.sleep(0.02)
            self.assertTrue(requests)
            req = json.loads(requests[0].read_text(encoding="utf-8"))
            self.assertEqual(req["messages"][0]["content"], "test")
            tmpfile = box / "answer.tmp"
            tmpfile.write_text('{"content":"verified reply"}', encoding="utf-8")
            tmpfile.replace(box / (req["id"]+".response.json"))
            thread.join(3)
            self.assertEqual(answer[0].content, "verified reply")

    def test_mailbox_retries_a_temporarily_locked_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            transport = SessionMailbox(tmp)
            with patch.object(Path, "read_text", side_effect=[PermissionError(), '{"content":"retried"}']), \
                 patch("evoagentx.models.session_mailbox.time.sleep") as wait:
                reply = transport.generate([{"role": "user", "content": "ping"}])
            wait.assert_called_once_with(0.25)
            self.assertEqual(reply.content, "retried")
