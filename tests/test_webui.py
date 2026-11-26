from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import webui

SCENARIOS = ("scenario_1_software_engineering 2", "scenario_2_newsroom 2", "scenario_3_securities_fund 2")
IDS = ["scenario_1_software_engineering", "scenario_2_newsroom", "scenario_3_securities_fund"]


def make_package(root: Path, names=SCENARIOS) -> Path:
    for name in names:
        (root / name).mkdir(parents=True)
        (root / name / "01_role_initialization.md").write_text("roles", encoding="utf-8")
    return root.resolve()  # macOS 临时目录在 /var → /private/var 符号链接之后


class ResolvePackageTest(unittest.TestCase):
    """老师现场发来的 zip/文件夹 → (测试根目录, 要跑的场景 id)。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        patcher = mock.patch.object(webui, "RESULTS", self.base / "results")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_scenario_folder_runs_only_that_scenario(self) -> None:
        root = make_package(self.base / "Mid_Test")
        test_root, ids = webui.resolve_package(str(root / SCENARIOS[0]))
        self.assertEqual((test_root, ids), (root, [IDS[0]]))

    def test_root_runs_every_scenario_in_canonical_order(self) -> None:
        root = make_package(self.base / "Mid_Test")
        self.assertEqual(webui.resolve_package(str(root)), (root, IDS))

    def test_wrapper_directory_is_seen_through(self) -> None:
        root = make_package(self.base / "unzipped" / "Mid_Test")
        self.assertEqual(webui.resolve_package(str(root.parent)), (root, IDS))

    def test_zip_with_and_without_wrapper(self) -> None:
        source = make_package(self.base / "src")
        for arc_root, expected_count in (("Mid_Test/", 3), ("", 3)):
            archive = self.base / f"{arc_root.strip('/') or 'flat'}.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                for name in SCENARIOS:
                    zf.write(source / name / "01_role_initialization.md",
                             f"{arc_root}{name}/01_role_initialization.md")
            test_root, ids = webui.resolve_package(str(archive))
            self.assertEqual(len(ids), expected_count)
            self.assertTrue((test_root / SCENARIOS[0] / "01_role_initialization.md").is_file())

    def test_pasted_terminal_path_with_quotes_and_escaped_spaces(self) -> None:
        root = make_package(self.base / "Mid_Test")
        pasted = '"' + str(root / SCENARIOS[0]).replace(" ", "\\ ") + '"'
        self.assertEqual(webui.resolve_package(pasted), (root, [IDS[0]]))

    def test_unrelated_folder_is_a_clear_error(self) -> None:
        empty = self.base / "empty"
        empty.mkdir()
        with self.assertRaises(ValueError) as ctx:
            webui.resolve_package(str(empty))
        self.assertIn("01_role_initialization.md", str(ctx.exception))
        with self.assertRaises(ValueError):
            webui.resolve_package(str(self.base / "does-not-exist"))
        with self.assertRaises(ValueError):
            webui.resolve_package("   ")

    def test_unrecognized_scenario_name_is_rejected(self) -> None:
        root = make_package(self.base / "odd", names=("scenario_9_unknown 2",))
        with self.assertRaises(ValueError) as ctx:
            webui.resolve_package(str(root))
        self.assertIn("scenario_9_unknown 2", str(ctx.exception))

    def test_corrupt_zip_is_a_clear_error(self) -> None:
        broken = self.base / "broken.zip"
        broken.write_bytes(b"not a zip")
        with self.assertRaises(zipfile.BadZipFile):
            webui.resolve_package(str(broken))


class DriverScenarioLookupTest(unittest.TestCase):
    def test_conventional_and_prefixed_directory_names(self) -> None:
        driver = webui._driver()
        root = make_package(self.base_for_lookup())
        self.assertEqual(driver.scenario_ids_for([root / name for name in SCENARIOS]), IDS)
        self.assertEqual(driver.scenario_ids_for([root / "scenario_2_newsroom_v3"]), [IDS[1]])
        self.assertEqual(driver.scenario_ids_for([root / "unrelated"]), [])

    def base_for_lookup(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name) / "root"

    def test_missing_scenario_directory_has_readable_error(self) -> None:
        driver = webui._driver()
        empty = Path(self.base_for_lookup()).parent / "empty"
        empty.mkdir()
        with self.assertRaises(SystemExit) as ctx:
            driver.scenario_dir(empty, IDS[0])
        self.assertIn(IDS[0], str(ctx.exception))


class StartJobTest(unittest.TestCase):
    """两种发起入口的接线：不调用模型，用替身进程检查命令行与状态。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        for patcher in (mock.patch.object(webui, "RESULTS", self.base / "results"),
                        mock.patch.object(webui.Job, "jobs", {})):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_goal_job_keeps_identity_and_command(self) -> None:
        fake = mock.MagicMock()
        fake.poll.return_value = None
        with mock.patch.object(webui.subprocess, "Popen", return_value=fake) as popen:
            job = webui.start_goal_job("写一个判断回文的函数")
        cmd = popen.call_args.args[0]
        self.assertEqual((job.job_id[:6], job.kind, job.goal), ("webui-", "goal", "写一个判断回文的函数"))
        self.assertIs(webui.Job.jobs[job.job_id], job)
        self.assertIn("--output", cmd)
        self.assertEqual(cmd[cmd.index("run") + 1], "写一个判断回文的函数")
        self.assertEqual(job.status()["job_id"], job.job_id)  # 页面按这个 id 轮询消息

    def test_package_job_scopes_to_selected_scenario_and_task(self) -> None:
        fake = mock.MagicMock()
        fake.poll.return_value = None
        root = make_package(self.base / "Mid_Test")
        with mock.patch.object(webui.subprocess, "Popen", return_value=fake) as popen:
            test_root, ids = webui.resolve_package(str(root / SCENARIOS[0]))
            job = webui.start_package_job(test_root, ids, ["task_1"])
        cmd = popen.call_args.args[0]
        self.assertEqual(cmd[cmd.index("--scenarios") + 1:cmd.index("--output")], [IDS[0]])
        self.assertEqual(cmd[cmd.index("--tasks") + 1:], ["task_1"])
        self.assertEqual(Path(cmd[cmd.index("--mid-test-dir") + 1]), root)
        self.assertEqual(job.kind, "scenario")
        self.assertIn(IDS[0], job.goal)
        self.assertFalse(job.out_dir.exists())  # 预建会让驱动启动即崩溃
        self.assertTrue(job.log_path.exists())

    def real_job(self, code: str, out_dir: Path) -> webui.Job:
        job = webui.Job("unit-job", "goal", "label", [sys.executable, "-c", code], out_dir,
                        self.base, log_path=self.base / "job.log")
        job.process.wait(timeout=20)
        return job

    def test_crashed_process_reports_returncode_and_log_tail(self) -> None:
        job = self.real_job("print('boom: bad input'); raise SystemExit(3)", self.base / "a")
        status = job.status()
        self.assertEqual((status["state"], status["returncode"]), ("failed", 3))
        self.assertIn("boom: bad input", status["log_tail"])

    def test_clean_exit_without_output_is_failed_not_stuck_running(self) -> None:
        status = self.real_job("pass", self.base / "b").status()
        self.assertEqual(status["state"], "failed")
        self.assertEqual(status["returncode"], 0)

    def test_scenario_job_lists_task_results(self) -> None:
        out_dir = self.base / "c"
        (out_dir / IDS[0]).mkdir(parents=True)
        (out_dir / "overall_summary.json").write_text("{}", encoding="utf-8")
        (out_dir / IDS[0] / "task_1_result.json").write_text(json.dumps({"status": "completed"}), encoding="utf-8")
        (out_dir / IDS[0] / "task_2_result.json").write_text(json.dumps({"status": "failed"}), encoding="utf-8")
        status = self.real_job("pass", out_dir).status()
        self.assertEqual(status["state"], "completed")
        self.assertEqual(status["tasks"], [{"task": f"{IDS[0]}/task_1", "status": "completed"},
                                           {"task": f"{IDS[0]}/task_2", "status": "failed"}])

    def test_goal_that_needs_clarification_surfaces_the_question(self) -> None:
        out_dir = self.base / "d"
        out_dir.mkdir()
        (out_dir / "result.json").write_text(
            json.dumps({"status": "needs_input", "question": "需要登录吗？"}), encoding="utf-8")
        status = self.real_job("pass", out_dir).status()
        self.assertEqual((status["state"], status["result_status"]), ("completed", "needs_input"))
        self.assertEqual(status["question"], "需要登录吗？")


class MessageTailTest(unittest.TestCase):
    def test_only_messages_written_after_launch_are_followed(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        run_dir = Path(tmp.name) / "run"
        run_dir.mkdir()
        old = run_dir / "messages.jsonl"
        old.write_text('{"sender": "stale"}\n', encoding="utf-8")
        started = time.time() + 1  # 把“启动时刻”放在旧文件之后
        job = webui.Job("unit", "goal", "label", [sys.executable, "-c", "pass"], run_dir, run_dir)
        job.started_at = started
        self.assertIsNone(job.messages_path())
        fresh = run_dir / "new" / "messages.jsonl"
        fresh.parent.mkdir()
        time.sleep(0.02)
        fresh.write_text('{"sender": "fresh"}\n', encoding="utf-8")
        self.assertEqual(job.messages_path(), fresh)
        job.process.wait(timeout=20)


if __name__ == "__main__":
    unittest.main()
