from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from evoagentx.config import Config
from evoagentx.skills.library import SkillLibrary
from evoagentx.tools.primary_source import DEFAULT_REGISTRY, PrimarySourceTool, _NoRedirect


class PrimarySourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tool = PrimarySourceTool(workspace=self.root, allow_network=False)

    def test_real_archives_are_complete_and_offline(self):
        with patch("evoagentx.tools.primary_source.build_opener") as network:
            liang = self.tool(mode="read", source_id="liang-2023-detector-bias", line_count=100)
            weber = self.tool(mode="read", source_id="weber-wulff-2023-detectors", line_count=100)
        self.assertTrue(liang.success, liang.error)
        self.assertTrue(weber.success, weber.error)
        self.assertIn("61.3%", liang.result["text"])
        self.assertIn("97.8%", liang.result["text"])
        self.assertIn("--- PDF PAGE 1 ---", weber.result["text"])
        self.assertGreater(weber.result["total_lines"], 1000)
        self.assertFalse(liang.result["live_retrieved"])
        self.assertEqual(liang.result["claim_verification"], "NOT_ASSESSED")
        network.assert_not_called()

    def test_read_paginates_without_fabricating_missing_lines(self):
        result = self.tool(mode="read", source_id="weber-wulff-2023-detectors", start_line=520, line_count=10)
        self.assertTrue(result.success, result.error)
        self.assertIn("14 detection tools", result.result["text"])
        self.assertTrue(result.result["truncated"])
        failed = self.tool(mode="read", source_id="liang-2023-detector-bias", start_line=999999)
        self.assertFalse(failed.success)
        self.assertFalse(failed.result["body_available"])

    def test_missing_archive_and_network_disabled_are_real_failures(self):
        for mode in ("read", "fetch"):
            result = self.tool(mode=mode, source_id="hkust-unitree-2026-mou")
            self.assertFalse(result.success)
            self.assertFalse(result.result["body_available"])
            self.assertNotIn("text", result.result)
        attempts = (self.root / "primary_source_evidence" / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(attempts), 2)

    def test_unknown_source_or_arbitrary_url_never_uses_network(self):
        with patch("evoagentx.tools.primary_source.build_opener") as network:
            for source in ("https://127.0.0.1/", "http://localhost/admin", "unknown"):
                self.assertFalse(self.tool(mode="fetch", source_id=source).success)
            self.assertFalse(self.tool(mode="fetch", url="https://example.com").success)
        network.assert_not_called()

    def test_http_failure_not_relabelled_as_archive_success(self):
        self.tool.allow_network = True
        for status in (403, 404, 429, 302):
            with self.subTest(status=status):
                with patch("evoagentx.tools.primary_source.build_opener") as opener:
                    opener.return_value.open.side_effect = HTTPError("https://publisher.invalid", status, "failed", {}, None)
                    result = self.tool(mode="fetch", source_id="liang-2023-detector-bias")
                self.assertFalse(result.success)
                self.assertEqual(result.result["http_status"], status)
                self.assertFalse(result.result["body_available"])
                self.assertFalse(result.result["live_retrieved"])
                self.assertIn("offline_alternative", result.result)
                self.assertNotIn("text", result.result)

    def test_redirect_handler_does_not_follow_unreviewed_destinations(self):
        self.assertIsNone(_NoRedirect().redirect_request(None, None, 302, "", {}, "http://127.0.0.1/"))

    def test_http_200_challenge_is_not_article_evidence(self):
        self.tool.allow_network = True
        raw = b"<html><title>Client Challenge</title><body>" + b"Checking your browser. " * 30 + b"</body></html>"
        with patch("evoagentx.tools.primary_source.build_opener") as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.status, response.headers = 200, {"Content-Type": "text/html"}
            response.read.return_value = raw
            response.geturl.return_value = "https://link.springer.com/article/10.1007/s40979-023-00146-z"
            result = self.tool(mode="fetch", source_id="weber-wulff-2023-detectors")
        self.assertFalse(result.success)
        self.assertIn("challenge", result.error)
        self.assertFalse(result.result["body_available"])

    def test_live_original_is_saved_and_dated_without_truth_claim(self):
        self.tool.allow_network = True
        raw = (DEFAULT_REGISTRY.parent / "liang_2023.xml").read_bytes()
        with patch("evoagentx.tools.primary_source.build_opener") as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.status, response.headers = 200, {"Content-Type": "application/xml"}
            response.read.return_value = raw
            response.geturl.return_value = "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10382961/fullTextXML"
            result = self.tool(mode="fetch", source_id="liang-2023-detector-bias", line_count=2)
        self.assertTrue(result.success, result.error)
        self.assertEqual(Path(result.result["artifact_path"]).read_bytes(), raw)
        self.assertTrue(result.result["live_retrieved"])
        self.assertEqual(result.result["claim_verification"], "NOT_ASSESSED")
        self.assertNotEqual(result.result["retrieved_at"], result.result["published_at"])

    def _registry_with_archive(self, archive_file, expected_hash):
        record = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))["sources"][0]
        record["archive"]["file"] = archive_file
        record["archive"]["sha256"] = expected_hash
        registry = self.root / "manifest.json"
        registry.write_text(json.dumps({"sources": [record]}), encoding="utf-8")
        return PrimarySourceTool(workspace=self.root / "workspace", registry_path=registry, allow_network=False)

    def test_archive_tampering_fails_closed(self):
        (self.root / "source.xml").write_bytes(b"tampered")
        tool = self._registry_with_archive("source.xml", "0" * 64)
        result = tool(mode="read", source_id="liang-2023-detector-bias")
        self.assertFalse(result.success)
        self.assertIn("SHA-256", result.error)
        self.assertNotIn("text", result.result)

    def test_archive_path_cannot_escape_catalogue(self):
        tool = self._registry_with_archive("../outside.xml", "0" * 64)
        result = tool(mode="read", source_id="liang-2023-detector-bias")
        self.assertFalse(result.success)
        self.assertIn("escapes", result.error)

    def test_catalogue_does_not_claim_unarchived_sources_read(self):
        result = self.tool(mode="search", query="HKUST")
        record = result.result["sources"][0]
        self.assertFalse(record["archive_available"])
        self.assertEqual(record["claim_verification"], "NOT_ASSESSED")

    def test_explicit_main_flow_tool_permission_and_full_sop(self):
        cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(self.root / "runtime"), agents=[
            {"name": "reporter", "role": "reporter", "tools": ["file_tool", "primary_source"]},
            {"name": "restricted", "role": "researcher", "tools": ["search"], "shared_read": False,
             "browser_check": False, "file_import": False, "ask_user": False},
        ])
        agents = cfg.build_agents()
        self.assertIn("primary_source", [tool.name for tool in agents[0].tools])
        self.assertNotIn("primary_source", [tool.name for tool in agents[1].tools])
        library = SkillLibrary.from_directory(DEFAULT_REGISTRY.parents[2] / "configs" / "skills")
        text = library.render_for("reporter", ["research", "writing"])
        self.assertIn("禁止自撰三段", text)
        self.assertNotIn("（截断）", text)


if __name__ == "__main__":
    unittest.main()
