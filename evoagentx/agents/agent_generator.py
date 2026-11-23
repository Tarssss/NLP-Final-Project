from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ..core.module_utils import parse_json_from_text
from .agent import Agent


class AgentSpecification(BaseModel):
    """Model-controlled descriptive fields; runtime and credentials stay inherited."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(pattern=r"^[A-Za-z0-9_-]+$")
    description: str = ""
    role: str = "general"
    capabilities: list[str] = Field(default_factory=list)
    system_prompt: str = ""
    tools: list[str] = Field(default_factory=list)


class AgentGenerator(Agent):
    """Generate a worker specification under an explicit caller tool whitelist."""

    def generate_spec(self, task: str, *, allowed_tools: list[str],
                      existing_names: list[str] | None = None) -> dict[str, Any]:
        if self.llm is None:
            raise ValueError("AgentGenerator requires an LLM")
        if not isinstance(allowed_tools, list) or not all(isinstance(name, str) for name in allowed_tools):
            raise ValueError("allowed_tools must be an explicit list of tool names")
        response = self.llm.generate([
            {"role": "system", "content":
             "Generate one specialized worker as a JSON object with fields name, description, role, "
             "capabilities, system_prompt, tools. Name uses only letters, digits, hyphen, underscore. "
             "Never provide runtime paths, credentials, model overrides, or other fields. "
             "Select tools only from this caller-authorized list: " + json.dumps(allowed_tools) +
             ". Do not reuse these names: " + json.dumps(existing_names or [])},
            {"role": "user", "content": task},
        ])
        spec = AgentSpecification.model_validate(parse_json_from_text(response.content)).model_dump()
        unauthorized = set(spec["tools"]) - set(allowed_tools)
        if unauthorized:
            raise ValueError(f"Generated Agent requested unauthorized tools: {sorted(unauthorized)}")
        if spec["name"] in (existing_names or []):
            raise ValueError(f"Generated Agent name already exists: {spec['name']}")
        # 生成 Agent 的工具以 allowed_tools 为授权边界，不附加默认工具
        # （跨工作区只读审阅、真实浏览器验证、产物导入、用户提问均需调用方显式授权）。
        spec["shared_read"] = False
        spec["signoff"] = False
        spec["browser_check"] = False
        spec["file_import"] = False
        spec["ask_user"] = False
        return spec

    def generate(self, task: str, *, config: Any, allowed_tools: list[str]) -> Agent:
        # Reuse Config's backend, workspace, memory, approval and tool construction.
        from ..config import Config

        if not isinstance(config, Config):
            raise TypeError("config must be an existing Config")
        spec = self.generate_spec(task, allowed_tools=allowed_tools,
                                  existing_names=[s.get("name", "") for s in config.agents])
        candidate = Config.model_validate({**config.model_dump(), "agents": [spec]})
        candidate._root = config._root
        return candidate.build_agents()[0]
