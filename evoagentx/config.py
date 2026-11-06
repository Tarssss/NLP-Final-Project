from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .agents.action_agent import ActionAgent
from .agents.agent import Agent
from .hitl.approval_manager import ApprovalManager
from .memory.long_term_memory import LongTermMemory
from .memory.memory_manager import MemoryManager
from .models.model_utils import get_llm
from .tools.file_tool import FileTool
from .tools.git_tool import GitTool
from .tools.interpreter_python import PythonInterpreter
from .tools.search_base import SearchTool
from .tools.tool import Tool
from .utils.env import load_dotenv
from .utils.workspace import AgentWorkspace


class Config(BaseModel):
    """EvoAgentX 风格的总配置：llm_config + agents。

    TODO(UNFINISHED): 对齐真实仓库的 process_llm_config / process_agents_data，
    支持字符串引用、环境变量注入与更多模型配置校验。
    """

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True, protected_namespaces=())

    llm_config: dict[str, Any]
    agents: list[dict[str, Any]] = Field(default_factory=list)

    @classmethod
    def from_file(cls, path: str) -> "Config":
        # 先加载项目根目录的 .env，保证 HKGAI_API_KEY 可用。
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        return cls.model_validate(data)

    def build_agents(self) -> list[Agent]:
        out: list[Agent] = []
        for spec in self.agents:
            cfg = spec.get("llm_config") or self.llm_config
            llm = get_llm(cfg)
            name = spec.get("name", f"agent-{len(out)}")
            workspace = AgentWorkspace(root=Path("workspaces") / name)
            workspace.ensure()
            tool_map: dict[str, Tool] = {
                "file_tool": FileTool(workspace=workspace.root),
                "python_interpreter": PythonInterpreter(workspace=workspace.root),
                "search": SearchTool(),
                "git": GitTool(),
            }
            tool_names = spec.get("tools", ["file_tool", "python_interpreter"])
            tools = [tool_map[n] for n in tool_names if n in tool_map]
            memory = LongTermMemory(storage_path=Path("memory_store") / f"{name}.jsonl")
            out.append(
                ActionAgent(
                    name=name,
                    description=spec.get("description", ""),
                    role=spec.get("role", "general"),
                    capabilities=spec.get("capabilities", []),
                    llm=llm,
                    system_prompt=spec.get("system_prompt"),
                    tools=tools,
                    workspace=workspace,
                    long_term_memory=memory,
                    memory_manager=MemoryManager(long_term=memory),
                    use_long_term_memory=True,
                    approval_manager=ApprovalManager(),
                )
            )
        return out

