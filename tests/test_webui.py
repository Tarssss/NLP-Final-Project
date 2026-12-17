from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.error
import urllib.request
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


class SingleTaskPackageTest(unittest.TestCase):
    """老师现场发单任务包：不改文件名、不加占位文件，直接可跑。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.driver = webui._driver()

    def scenario(self, *files: str) -> Path:
        sdir = self.base / "scenario_1_software_engineering"
        sdir.mkdir(parents=True, exist_ok=True)
        for name in files:
            (sdir / name).write_text("# 任务\n```text\n写一个失物招领 CLI\n```", encoding="utf-8")
        return sdir

    def test_tasks_present_only_task_1(self) -> None:
        sdir = self.scenario("01_role_initialization.md", "02_task_1.md")
        self.assertEqual(self.driver.tasks_present(sdir), ["task_1"])

    def test_bare_02_task_md_is_accepted_as_task_1(self) -> None:
        sdir = self.scenario("01_role_initialization.md", "02_task.md")
        self.assertEqual(self.driver.tasks_present(sdir), ["task_1"])
        goals = self.driver.parse_tasks(sdir, ["task_1", "task_2"])
        self.assertEqual(list(goals), ["task_1"])

    def test_parse_tasks_skips_missing_task_2_instead_of_crashing(self) -> None:
        sdir = self.scenario("02_task_1.md")
        goals = self.driver.parse_tasks(sdir, ["task_1", "task_2"])
        self.assertEqual(list(goals), ["task_1"])
        self.assertIn("失物招领", goals["task_1"])

    def test_parse_tasks_errors_when_no_requested_file_exists(self) -> None:
        sdir = self.scenario()  # 只有目录本身
        with self.assertRaises(SystemExit):
            self.driver.parse_tasks(sdir, ["task_2"])

    def test_available_tasks_reports_single_task_package(self) -> None:
        self.assertEqual(webui.available_tasks(self.scenario("02_task_1.md").parent, [IDS[0]]), ["task_1"])

    def test_available_tasks_unions_selected_scenarios(self) -> None:
        root = self.base / "Mid_Test"
        for name, files in ((SCENARIOS[0], ("02_task_1.md",)),
                            (SCENARIOS[1], ("02_task_1.md", "03_task_2.md"))):
            sdir = root / name
            sdir.mkdir(parents=True)
            (sdir / "01_role_initialization.md").write_text("roles", encoding="utf-8")
            for file in files:
                (sdir / file).write_text("```text\n目标\n```", encoding="utf-8")
        self.assertEqual(webui.available_tasks(root, [IDS[0], IDS[1]]), ["task_1", "task_2"])


class LaunchEndpointTest(unittest.TestCase):
    """HTTP 接口层：单任务包勾了两个 Task 也能启动，并把过滤结果告知页面。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.fake = mock.MagicMock()
        self.fake.poll.return_value = None
        patchers = [mock.patch.object(webui, "RESULTS", self.base / "results"),
                    mock.patch.object(webui.Job, "jobs", {}),
                    mock.patch.object(webui.subprocess, "Popen", return_value=self.fake)]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        root = self.base / "Mid_Test"
        sdir = root / SCENARIOS[0]
        sdir.mkdir(parents=True)
        (sdir / "01_role_initialization.md").write_text("roles", encoding="utf-8")
        (sdir / "02_task_1.md").write_text("```text\n目标\n```", encoding="utf-8")
        self.source = str(sdir)
        self.server = webui.ThreadingHTTPServer(("127.0.0.1", 0), webui.Handler)
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_port}/api/launch_scenario"

    def post(self, body: dict) -> dict:
        request = urllib.request.Request(
            self.url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read())

    def test_single_task_package_with_both_boxes_checked_gets_filtered_with_note(self) -> None:
        response = self.post({"source": self.source, "tasks": ["task_1", "task_2"]})
        self.assertIn("job_id", response)
        self.assertEqual(response["note"], "该包只有 task_1，已按实际存在的任务运行")
        cmd = webui.subprocess.Popen.call_args.args[0]
        self.assertEqual(cmd[cmd.index("--tasks") + 1:], ["task_1"])

    def test_package_without_any_task_file_is_a_clear_error(self) -> None:
        root = self.base / "empty" / SCENARIOS[0]
        root.mkdir(parents=True)
        (root / "01_role_initialization.md").write_text("roles", encoding="utf-8")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post({"source": str(root), "tasks": ["task_1"]})
        self.assertEqual(ctx.exception.code, 400)
        self.assertIn("02_task_1.md", ctx.exception.read().decode())


class SayEndpointTest(unittest.TestCase):
    """/api/say：人类插话写入运行收件箱，驱动中继后进群聊。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        for patcher in (mock.patch.object(webui, "RESULTS", self.base / "results"),
                        mock.patch.object(webui.Job, "jobs", {})):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.server = webui.ThreadingHTTPServer(("127.0.0.1", 0), webui.Handler)
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_port}/api/say"

    def scenario_job(self, kind: str = "scenario") -> webui.Job:
        out_dir = self.base / "run"
        (out_dir / "s1").mkdir(parents=True, exist_ok=True)
        (out_dir / "s1" / "messages.jsonl").write_text('{"sender": "lead"}\n', encoding="utf-8")
        time.sleep(0.02)
        (out_dir / "s2").mkdir(exist_ok=True)
        (out_dir / "s2" / "messages.jsonl").write_text('{"sender": "dev"}\n', encoding="utf-8")
        job = webui.Job("unit-say", kind, "label",
                        [sys.executable, "-c", "import time; time.sleep(30)"], out_dir, out_dir)
        webui.Job.jobs[job.job_id] = job
        self.addCleanup(lambda: (job.process.kill(), job.process.wait(timeout=10)))
        return job

    def post(self, body: dict) -> dict:
        request = urllib.request.Request(
            self.url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read())

    def test_say_targets_most_recently_speaking_scenario_by_default(self) -> None:
        job = self.scenario_job()
        response = self.post({"job_id": job.job_id, "text": "先别动数据库"})
        self.assertTrue(response["ok"])
        self.assertEqual(response["scenario"], "s2")  # s2 的 messages.jsonl 更新
        inbox = json.loads((self.base / "run" / "s2" / "human_inbox.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(inbox["text"], "先别动数据库")

    def test_say_honors_explicit_scenario(self) -> None:
        job = self.scenario_job()
        response = self.post({"job_id": job.job_id, "text": "s1 优先", "scenario": "s1"})
        self.assertEqual(response["scenario"], "s1")
        self.assertTrue((self.base / "run" / "s1" / "human_inbox.jsonl").is_file())

    def test_say_rejects_unknown_job_empty_text_and_unknown_scenario(self) -> None:
        self.scenario_job()
        for body, fragment in (({"job_id": "nope", "text": "hi"}, "未知 job_id"),
                               ({"job_id": "unit-say", "text": "   "}, "消息不能为空"),
                               ({"job_id": "unit-say", "text": "hi", "scenario": "s9"}, "未知场景目录")):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.post(body)
            self.assertEqual(ctx.exception.code, 400)
            self.assertIn(fragment, ctx.exception.read().decode())

    def test_say_rejects_goal_runs_and_goalless_directories(self) -> None:
        job = self.scenario_job(kind="goal")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post({"job_id": job.job_id, "text": "hi"})
        self.assertIn("课程任务包", ctx.exception.read().decode())
        empty = self.base / "run2"
        empty.mkdir()
        job2 = webui.Job("unit-say2", "scenario", "label",
                         [sys.executable, "-c", "import time; time.sleep(30)"], empty, empty)
        webui.Job.jobs[job2.job_id] = job2
        self.addCleanup(lambda: (job2.process.kill(), job2.process.wait(timeout=10)))
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post({"job_id": job2.job_id, "text": "hi"})
        self.assertIn("还没有场景开始发言", ctx.exception.read().decode())


class InboxRelayTest(unittest.TestCase):
    """HumanInboxRelay：增量消费、坏行跳过、半行不消费、会话未就绪时保序暂存。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.inbox = Path(tmp.name) / "human_inbox.jsonl"
        self.driver = webui._driver()
        self.delivered: list[str] = []
        self.holder = types.SimpleNamespace(session=None)
        self.relay = self.driver.HumanInboxRelay(self.inbox, self.holder)

    def test_incremental_delivery_with_bad_and_partial_lines(self) -> None:
        self.inbox.write_text('not json\n{"text": "先别动数据库"}\n{"text": "没写完', encoding="utf-8")
        self.assertEqual(self.relay.poll_once(), [])  # 会话未就绪：好行暂存，坏行已跳过
        self.holder.session = types.SimpleNamespace(human_message=self.delivered.append)
        self.assertEqual(self.relay.poll_once(), ["先别动数据库"])  # 坏行不投递；半行不消费
        with self.inbox.open("a", encoding="utf-8") as stream:
            stream.write('"}\n{"text": "第二条"}\n')
        self.assertEqual(self.relay.poll_once(), ["没写完", "第二条"])

    def test_missing_inbox_file_is_harmless_and_stop_joins_thread(self) -> None:
        self.assertEqual(self.relay.poll_once(), [])
        self.relay.start()
        self.relay.stop()
        self.assertEqual(self.relay.poll_once(), [])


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
