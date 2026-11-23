# 六项作业成品与复验入口

解压后从本页打开成品。正文与交互界面使用题目的英语，项目报告和使用指引为中文。

三组共六题均运行完成，每题四个角色均参与。项目记录了 45 个子任务、164 组本地推理往返与 232 次工具调用。原始记录中的外部验收字段均为空。

| 原题 | 成品 | 怎样查看 |
|---|---|---|
| S1-1 会议室预订 | [预订程序与运行说明](deliverables/roomline/README.md) | 启动下方本地服务，打开预约表单，在两个浏览器中尝试预订同一时段。 |
| S1-2 房间使用仪表盘 | [带仪表盘的页面](deliverables/roomline/index.html) | 通过同一服务浏览，在页面内选择起止日期、切换房间对比指标。 |
| S2-1 校园 AI 报道 | [报道正文](deliverables/campus-news/article.md) · [网站、邮件及社媒文案](deliverables/campus-news/channels.md) | 报道香港科技大学与宇树科技的合作公告，区分已公布计划与可申请机会。 |
| S2-2 AI 写作检测核查 | [面向师生的核查文章](deliverables/ai-detectors/article.md) | 文章解释误判率的分母，以及如何对待单篇学生作业的检测结果。 |
| S3-1 模拟投资 | [完整方案](deliverables/investment/fund_manager/proposal.md) · [通俗客户说明](deliverables/investment/marketing/client_intro.md) · [签发记录](deliverables/investment/fund_manager/SIGNOFF.md) | 从 100 万港元出发，对照配置、情景假设和压力损失。 |
| S3-2 半导体展望 | [逐页 HTML 演示](deliverables/semiconductors/slides.html) · [一手来源](deliverables/semiconductors/sources.md) | 双击 HTML，用键盘或屏幕按钮翻页。研究资料截点为 2026 年 11 月 19 日。 |

## 运行预订系统

在解压后的项目根目录运行，应用只依赖 Python 标准库。

```console
python deliverables/roomline/server.py
```

保持终端运行，浏览器打开 `http://127.0.0.1:8765/`。预订和仪表盘读取同一份 SQLite 数据库。首次查看可将仪表盘区间设为 `2026-11-20` 至 `2026-11-23`，查看本轮测试通过服务写入的记录。要从空库体验，可改用 `python deliverables/roomline/server.py --db roomline-new.sqlite3`。程序随附的房间和预约是教学演示数据。

## 查验证据

- [项目报告 PDF](output/pdf/Project_Report_zh.pdf) 解释旧记录中发现的缺陷、修订方法、本轮实验及其限制。
- [六次运行摘要](results/v14/session_summary.json) 列出原题、角色、子任务、用到的工具和每题的原始记录路径。三个场景并行，同组两题顺序执行。澄清使用通用脚本回复，每个场景由一名当前会话工作者承担规划与四个角色的推理。HKGAI 调用为零。此次补充实验未产生课程指定模型的可比分数。
- [成品复验](results/v14/delivery_checks.json) 记录对发布副本执行的检查。[成品来源](results/v14/product_origins.json) 将每份成品对应到具体任务归档及 SHA-256。[回归测试](results/v14/tests.xml) 和[历史缺陷回放](results/v14/a02_replay.json) 可分别查看。
- [历史评分文件](results/v12-full-v2/judge_results.json) 属于来件 v1.3 的六项 HKGAI 自评。新运行保留调度状态、实际交付物和验证观察，课程成绩由教师评定。

本轮部分原始 `MANIFEST.json` 的导入哈希字段为空。六次运行摘要中的 `file_import_receipts` 从实际工具返回值重新提取完整哈希，可与成果文件校对。软件第一题的一次文件读取因 Windows 临时占用触发重试，调度随后完成；交付版也增加了针对短暂文件占用的回归用例。

