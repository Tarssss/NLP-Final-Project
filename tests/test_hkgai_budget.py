from __future__ import annotations

import json
import unittest
from unittest import mock

from evoagentx.models import hkgai_model
from evoagentx.models.hkgai_model import HKGAILM, MAX_OUTPUT_CEILING


def fake_response(payload: dict, status_code: int = 200) -> mock.Mock:
    resp = mock.Mock()
    resp.status_code = status_code
    resp.json.return_value = payload
    return resp


def completion(content: str, finish_reason: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": content},
                         "finish_reason": finish_reason}], "usage": {}}


class OutputBudgetEscalationTest(unittest.TestCase):
    def _llm(self) -> HKGAILM:
        return HKGAILM(base_url="https://unit.test/v1", model="m", api_key="k",
                       timeout=5, max_retries=0, temperature=0, max_tokens=32768)

    def test_escalates_budget_on_length_truncation_until_content(self) -> None:
        llm = self._llm()
        payloads: list[int] = []
        with mock.patch.object(hkgai_model.httpx, "post") as post:
            def handler(url, headers=None, json=None, timeout=None):
                payloads.append(json["max_tokens"])
                if len(payloads) < 2:
                    return fake_response(completion("", "length"))  # 第一次截断
                return fake_response(completion("done", "stop"))
            post.side_effect = handler
            response = llm.generate([{"role": "user", "content": "long task"}])
        self.assertEqual(response.content, "done")
        self.assertEqual(payloads, [32768, MAX_OUTPUT_CEILING])  # 32768 → 提额到封顶 65536

    def test_no_escalation_on_normal_finish(self) -> None:
        llm = self._llm()
        payloads: list[int] = []
        with mock.patch.object(hkgai_model.httpx, "post") as post:
            def handler(url, headers=None, json=None, timeout=None):
                payloads.append(json["max_tokens"])
                return fake_response(completion("ok", "stop"))
            post.side_effect = handler
            llm.generate([{"role": "user", "content": "hi"}])
        self.assertEqual(payloads, [32768])

    def test_escalation_is_bounded_by_ceiling(self) -> None:
        llm = HKGAILM(base_url="https://unit.test/v1", model="m", api_key="k",
                      timeout=5, max_retries=0, temperature=0, max_tokens=65536)
        calls: list[int] = []
        with mock.patch.object(hkgai_model.httpx, "post") as post:
            def handler(url, headers=None, json=None, timeout=None):
                calls.append(json["max_tokens"])
                return fake_response(completion("", "length"))
            post.side_effect = handler
            llm.generate([{"role": "user", "content": "impossible"}])
        self.assertEqual(calls, [65536])  # 已在封顶，不再重试


if __name__ == "__main__":
    unittest.main()
