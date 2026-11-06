"""演示 Agent 私有 workspace + 文件工具的最小闭环。"""

from pathlib import Path

from evoagentx.tools.file_tool import FileTool
from evoagentx.utils.workspace import AgentWorkspace


def main() -> None:
    ws = AgentWorkspace(root=Path("workspaces/executor"))
    tool = FileTool(workspace=ws.root)
    result = tool(mode="write", path="notes.txt", content="来自 executor 的私有文件\n")
    print("写入结果:", result)
    print("读回内容:", tool(mode="read", path="notes.txt"))


if __name__ == "__main__":
    main()

