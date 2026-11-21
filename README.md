# NLP Final Project v1.4
本项目包含三个四角色团队的六项 Mid_Test 作业、可运行的协作框架及验证记录。每个团队先完成第一项任务，再在同一会话和工作区处理第二项。

- [中文项目报告](output/pdf/Project_Report_zh.pdf) 与 [可编辑原稿](report/Project_Report_zh.md)
- [六项任务的交付索引](RESULTS.md)
- [运行指南](docs/RUN_GUIDE.md) 与 [原始测试协议](Mid_Test/README.md)
- [旧版六题的 HKGAI 评审](results/v12-full-v2/judge_results.json)、[新版测试记录](results/v14/tests.xml) 与 [基金历史缺陷回放](results/v14/a02_replay.json)

## 本地验证
在解压后的项目根目录、Python 3.11 虚拟环境内执行以下命令。完整的浏览器测试需要 Chromium。

```console
python -m pip install -r requirements-dev.txt
python -m playwright install chromium --only-shell
python -X utf8 scripts/run_mid_test.py --check-inputs
python -X utf8 -m pytest tests -q -rs
python -X utf8 main.py demo
python -X utf8 scripts/replay_a02.py --output runs/a02-check
```

## 运行记录
`results/v12-full-v2` 保留来件 v1.3 的模型评审、对话、任务结果及文字工件。PNG 和冗余的历史运行时工作区保存在原压缩包。六个旧任务的同模型自评分依次为 9、9、8、8、7、8。调度记录中的 `completed` 表示任务按流程执行到了终点，独立验收字段 `success` 在这六次旧记录中均为空。

`results/v14-session` 保存本次本地会话驱动的补充实验。项目执行原文解析、角色配置、依赖调度、工具调用和归档，当前 Codex 会话通过本地文件逐次回应推理请求。每个场景由一个会话工作者扮演该组四个角色并承担规划，角色间共享同一底层模型。每次原始请求和回复在该场景的 `mailbox`，工具观察和交付结果在 `task_1_result.json`、`task_2_result.json` 和 `artifacts`。澄清问题采用带记录的脚本应答。此模式使用当前会话，HKGAI 调用数为零。课程默认在线配置继续使用 HKGAI。

`results/v14` 另存本机回归测试、可重复的离线集成样例和 A-02 缺陷回放。这三类证据分别回答程序是否符合约定、工具能否协作，以及旧交付的具体错误能否被修正。

