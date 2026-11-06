"""顺序执行两个 Agent 的占位示例。

TODO(UNFINISHED): 接入任务图、依赖调度与结果汇总。
"""

from evoagentx.config import Config


def main() -> None:
    cfg = Config.from_file("configs/default.yaml")
    agents = cfg.build_agents()
    for agent in agents:
        print(f"[{agent.name}]", agent.run("示例：顺序 workflow"))


if __name__ == "__main__":
    main()

