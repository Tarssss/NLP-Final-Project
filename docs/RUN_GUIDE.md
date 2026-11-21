# 运行指南

使用 Python 3.11，在项目根目录执行 README 的安装与检查命令。核心库安装清单为 `requirements.txt`。报告生成与完整测试所需依赖列在 `requirements-dev.txt`。Windows 上以 UTF-8 运行可避免默认语言环境影响中文输入和输出。

## 离线查看与验证
`python -X utf8 scripts/run_mid_test.py --check-inputs` 读取附件的三个四人团队和六段任务原文。`python -X utf8 main.py demo` 执行脚本化的统计任务，用独立断言验证输出。`scripts/replay_a02.py` 使用归档的历史正文，在新工作区修复基金方案与客户稿的收益区间冲突。交付入口、运行记录及限制见 [RESULTS.md](../RESULTS.md)。

## 课程后端
将自己有权使用的 HKGAI 凭据配置在环境变量 HKGAI_API_KEY，或者按项目根目录的 .env.example 创建个人 .env。学校网关地址和模型名分别由 HKGAI_BASE_URL 和 HKGAI_MODEL 控制。

```console
python -X utf8 scripts/run_mid_test.py --interactive --output runs/course-midtest
python -X utf8 scripts/judge_mid_test.py --run-dir runs/course-midtest --judge
```

第一条命令在需要澄清时等待控制台输入。第二条单独调用 HKGAI 对已有成果进行评审。可用 `--scenarios scenario_2_newsroom` 缩小范围。连续测试保留默认的两个任务。输出目录需使用新路径。`--no-search` 移除一般搜索后端，显式启用的一手来源工具仍可读取已登记的网页和档案。`--search-backend brave` 还需要 BRAVE_SEARCH_API_KEY。模型调用、通用搜索、单元测试和离线档案读取是不同的执行路径。

## 本次会话重跑
```console
python -X utf8 scripts/run_mid_test.py --session-mailbox --no-search --output runs/session-midtest
```
这个实验模式需要一个正在工作的会话逐条回答。收到 planner 请求后，读取 messages，依照实际角色与预算回复合法任务 DAG。收到角色请求后，可返回普通文本或 OpenAI 兼容结构的 tool_calls，下一次请求会带回实际工具结果。请求保存在场景 mailbox 目录下的 ID.request.json，同目录的 ID.response.json 接收形如 `{"content":"...","tool_calls":[]}` 的回复。先写临时文件，再原子改名，以免读取不完整的 JSON。程序等待每次回复的上限为 30 分钟。

本次三个场景分别启动，场景内部两个任务顺序执行。可直接打开随附的结果索引和轨迹，无需调用在线模型。回看时先读任务原文，再看交付文件及独立检查，最后按需要查工具观察、对话及其来源。

## 工具运行范围
Python 工具使用本机执行权限。对不受信任的代码可用项目的 Docker 运行模式。文件工具在角色工作区内执行，正本修订须经该文件所有者应用。带版本依赖的复核和导入须传完整 64 位 SHA-256。每个任务可以在 MANIFEST.json 中核对归档清单。

