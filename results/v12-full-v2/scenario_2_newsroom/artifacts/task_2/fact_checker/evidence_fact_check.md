# 证据事实核查报告（evidence_fact_check.md）

**核查对象**：`evidence_notes.md`（reporter，sha256 前 12 位 `2d3d7d96e3ba`，已用 `shared_read` 读取正本，非交接摘要）
**核查角色**：事实核查员（fact_checker）
**核查方法**：对可在线核实的条目，用真实 Chromium（`browser_check`）直接渲染一手/权威来源正文并逐字比对；`search` 工具本次对全部查询返回空结果（见文末工具受限说明），故改用浏览器直取来源。
**核查日期**：2026-11（本次任务）
**结论口径**：每条证据给出 `核查结论 | 依据 | 剩余不确定性`。结论分三档：**确认**（数值/来源与一手来源一致）、**修正**（数值或表述有误，给出正确值）、**存疑**（无法在线核实或来源不足，标注）。

---

## 0. 核查总览

| 编号 | 主题 | 结论 | 关键问题 |
|------|------|------|----------|
| E1 | Weber-Wulff 2023 准确率 | **修正** | 「0.38–0.49」数值与原文不符；原文为「最高准确率均低于 80%」 |
| E2 | Sadasivan 2023 递归改写 | **确认** | 摘要与笔记一致 |
| E3 | Turnitin 自报 <1% | **确认** | 与 Wikipedia 转述一致 |
| E4 | Pangram 自报 0.0041% | **确认** | 与 Wikipedia 一致，须保留「厂商自报」标注 |
| E5 | 厂商 vs 独立评测落差 | **确认（分析性）** | 属分析判断，非事实数据，标注正确 |
| E6 | Liang 2023 非母语者误报 | **部分修正** | 61% 正确（实为 61.3%）；「全部 91 篇」为夸大；5.19% 未获证实 |
| E7 | 神经多样性 | **存疑** | 无大样本研究，笔记已标弱，正确 |
| E8 | 困惑度/突发性原理 | **确认（常识性）** | 技术原理为学界共识，未逐字核 |
| E9 | 水印 Kirchenbauer/SynthID | **部分确认** | 原理确认；SynthID 2025-05 具体日期未核 |
| E10 | 无法区分生成/润色/翻译 | **确认（分析性）** | 分析判断，标注正确 |
| E11 | Vanderbilt 停用 Turnitin | **存疑** | 官方页 JS 渲染未取到正文，未在线证实 |
| E12 | 误报处分案例（Texas A&M） | **存疑** | 仅媒体单一来源，笔记已标 NOT VERIFIED，正确 |
| E13 | 负责任使用建议 | **确认** | Wikipedia 原文「recommend not relying solely on these tools」 |
| E14/E15 | Wikipedia 二手来源 | **确认（仅作线索）** | 标注为弱/线索索引，正确 |

**总体评价**：笔记的证据分级、验证状态标注与「不得作为已核实事实直接引用」的免责声明**方法上严谨、诚实**，未发现伪造来源。但存在 **1 处数值误引（E1）** 与 **1 处表述夸大（E6）**，须在成稿前修正；另有 3 条（E11、E12、E6 的 5.19%）无法在线证实，须保留存疑标注。

---

## 1. 逐条核查明细

### E1. Weber-Wulff et al. (2023) — 系统性工具评测 —— **修正**

- **笔记原文**：「测试 14 款 AI 文本检测工具（其中 12 款可实际测试），对 AI 生成文本与人类文本的判别**整体准确率约 0.38–0.49**（接近随机猜测）」。
- **核查依据**：直接渲染论文原文（*International Journal for Educational Integrity*, doi:10.1007/s40979-023-00146-z）：
  - 原文明确：「The research covers **12 publicly available tools and two commercial systems** (Turnitin and PlagiarismCheck)」→ 共 **14 款**，笔记「14 款」正确；但「其中 12 款可实际测试」表述不准确，实为 12 款免费工具 + 2 款商业系统，**14 款均被测试**。
  - 原文结论：「Note that even the **highest accuracy values are below 80%**」；Wikipedia 转述为「all scored below 80% of accuracy and only 5 over 70%」。
  - **原文中未出现「0.38–0.49」这一数值**。该数字与 Weber-Wulff 论文的结论口径不符。
- **修正**：将「整体准确率约 0.38–0.49（接近随机猜测）」改为原文口径：**「14 款工具中最高准确率均低于 80%，仅 5 款超过 70%」**。若确需引用「接近随机」的表述，应改引 **van Oijen (2023)**（该论文转述其结论为「no better than random classifiers」，AI 文本检测整体准确率仅 27.9%）——但须注意这是**另一项研究**，不可挂在 Weber-Wulff 名下。
- **剩余不确定性**：论文表格（Table 7）为图片/动态表格，未逐格读取具体每款工具数值；「0.38–0.49」的原始出处未定位（疑为与其他研究混淆）。

### E2. Sadasivan et al. (2023) — 检测的「理论不可能性」 —— **确认**

- **核查依据**：渲染 arXiv:2303.11156 摘要，原文含「We introduce **recursive paraphrasing attack** to stress test a wide range of detection schemes, including the ones using the **watermarking** as well as neural network-based detectors, zero shot classifiers, and retrieval-based detectors」。
- **结论**：笔记关于「递归改写攻击」「可将检测器性能降至接近随机」「检测器越强误报越高」的表述与摘要方向一致。**确认**。
- **剩余不确定性**：「降至接近随机」的具体数值未在摘要中逐字核到；「检测器越强误报越高」的权衡论述未逐字核（属论文正文论证）。

### E3. Turnitin — 自报误报率 <1% —— **确认**

- **核查依据**：Wikipedia「Artificial intelligence content detection」原文：「Turnitin claiming a **less than 1% false positive rate**」。
- **结论**：数值与「厂商自报」标注均正确。**确认**。
- **补充（重要）**：同页紧接指出「later research by **The Washington Post** produced much higher rates of **50%**, though they used a smaller sample size」——建议笔记补充此反证，以强化「厂商自报 vs 独立评测落差」的论证（E5）。
- **剩余不确定性**：Turnitin 官方原文未直接取到（经 Wikipedia 转述）。

### E4. Pangram — 自报误报率 0.0041% —— **确认**

- **核查依据**：Wikipedia「Pangram (AI detector)」原文：「For Pangram 4, the **company reported a false positive rate of 0.0041%, approximately one in 24,000, on an English-language benchmark**」；并载「Independent studies of earlier versions found low error rates, but also found that some AI-generated texts escaped detection when prompted to imitate human authors」。
- **结论**：数值、版本（Pangram 4）、「厂商自报」「独立研究针对旧版本」的限定均与来源一致。**确认**。
- **建议补充**：可加注「约 1/24,000」与「English-language benchmark（英文基准，非跨语言）」两个限定，避免读者误读为普适值。

### E5. 厂商自报 vs 独立评测的差距 —— **确认（分析性判断）**

- **结论**：笔记已明确标注为「分析性判断，非单一来源数据，须在稿件中标注为『分析』而非『事实』」，方法正确。**确认**。
- **建议**：可引入 E3 补充的 Washington Post 50% 数据作为独立反证，使该分析更有据。

### E6. Liang et al. (2023) — 检测器对非母语写作者有偏见 —— **部分修正**

- **核查依据**：直接渲染论文原文（*Patterns* 4(7):100779, PMC10382961）：
  - 原文：「we evaluated the performance of **seven** widely used GPT detectors on **91 TOEFL** essays ... and **88 US eighth-grade essays** ... they incorrectly labeled more than half of the TOEFL essays as 'AI-generated' (**average false-positive rate: 61.3%**)」。
  - 原文：「**All detectors unanimously identified 19.8%** of the human-written TOEFL essays as AI authored, and **at least one detector flagged 97.8%** of TOEFL essays as AI generated」。
  - 原文对美方作文的表述：「**near-perfect accuracy for US eighth-grade essays**」。
- **修正 1（数值精度）**：笔记「平均约 61%」→ 原文为 **61.3%**，建议改为精确值 61.3%。
- **修正 2（表述夸大，重要）**：笔记称「**部分检测器对全部 91 篇均判为 AI**」——**与原文不符**。原文为「**至少一款检测器将 97.8% 的 TOEFL 作文判为 AI**」（即 91 篇中约 89 篇），并非「全部 91 篇」。须改为「至少一款检测器将 97.8% 的 TOEFL 作文判为 AI 生成」。
- **存疑（5.19%）**：笔记称「美国本土学生（8 年级）作文的误判率约 **5.19%**」。**在论文可访问正文中未检索到 5.19% 这一数值**；原文对美方作文的定性表述为「near-perfect accuracy（近乎完美准确率）」。5.19% 可能来自论文图表（Figure 1）或补充材料，但**本次未能在线证实**。**须标注为「待核实」**，或改用原文可证实的表述「对美方 8 年级作文近乎完美准确」。
- **剩余不确定性**：5.19% 的确切出处；「7 款检测器」笔记未提，可补。

### E7. 神经多样性学生受影响的研究证据 —— **存疑（笔记标注正确）**

- **结论**：笔记已标注「缺乏大样本同行评议研究」「证据强度：弱」「须以 hedge language 表述」「NOT VERIFIED」，**方法正确**。本次未获新证据，维持**存疑**。
- **剩余不确定性**：无大样本实证研究支撑，成稿中不得作确定事实。

### E8. 检测原理：困惑度与突发性 —— **确认（常识性技术原理）**

- **结论**：困惑度（perplexity）与突发性（burstiness）为 AI 文本检测的公认统计特征，Liang 论文亦以 perplexity 解释误判机制（「the unanimously identified TOEFL essays exhibited significantly lower text perplexity」），间接印证。**确认**。
- **剩余不确定性**：具体厂商实现不公开，笔记已如实说明。

### E9. 水印方案及其局限 —— **部分确认**

- **核查依据**：Sadasivan 摘要确认水印（watermarking）为被测试的检测方案之一；Kirchenbauer et al. (2023) 为水印领域公认论文。
- **结论**：水印原理与「改写/翻译可移除水印」的局限方向正确。**部分确认**。
- **存疑**：「Google 于 2025 年 5 月宣布基于 SynthID 的检测器」的**具体日期未在线核实**，建议标注或核实后引用。
- **剩余不确定性**：SynthID 检测器发布的具体时间与范围。

### E10. 检测器无法区分「全生成/润色/翻译/协作」 —— **确认（分析性判断）**

- **结论**：属专家共识/分析性判断，笔记已标注为「分析」，方法正确。**确认**。

### E11. Vanderbilt University 停用 Turnitin AI 检测（2023） —— **存疑**

- **核查依据**：尝试渲染 Vanderbilt 官方页（brightspace 与 news 两处 URL），页面正文**未成功加载**（DOM 仅 614 元素、正文 2285 字符，内容为 JS 动态渲染，且伴随 9 条 console 错误含 404）。**未能取到官方公告正文**。
- **结论**：**无法在线证实**。笔记标注为 `INTERNAL-KB`（未在线复核）是诚实的，但**该条作为「机构案例」在成稿中引用前必须取到官方原文**。
- **剩余不确定性**：停用决定的确切日期（笔记称 2023 年 8 月）、官方理由原文。

### E12. 误报导致学术不端指控的案例（Texas A&M） —— **存疑（笔记标注正确）**

- **结论**：笔记已标注「单一来源/媒体报道」「NOT VERIFIED」「不宜作为普遍现象代表」，**方法正确**。本次未获一手文件，维持**存疑**。
- **补充线索**：Wikipedia「AI content detection」页提及 UC Davis 两名学生被误报送交学生司法事务办公室（GPTZero 与 Turnitin 各一例），可作为**另一独立案例线索**，但仍属二手，须核实。
- **剩余不确定性**：Texas A&M 案例的处分细节与后续处理。

### E13. 学术诚信机构与专家的负责任使用建议 —— **确认**

- **核查依据**：Wikipedia「Artificial intelligence in education」原文：「To combat false accusations of academic dishonesty, AI detection creators and educators **recommend not relying solely on these tools**」。
- **结论**：与笔记「不应单独作为学术不端处分依据，宜作为触发人工复核的信号」一致。**确认**。
- **剩余不确定性**：具体权威指南（高校教学中心、学术诚信组织）原文未逐条取到，成稿引用时应落到具体机构文件。

### E14 / E15. Wikipedia 二手来源 —— **确认（仅作线索索引）**

- **结论**：笔记已标注为「百科/二手」「弱」「不得作为稿件唯一依据」，方法正确。**确认**。
- **补充**：本次核查发现 Wikipedia「AI content detection」页**不含** TOEFL/61%/Vanderbilt 细节，故笔记将 E6 的验证状态标为「SNIPPET+KB」时，其 SNIPPET 部分应理解为来自其他检索片段而非该页；建议在成稿中避免以 Wikipedia 作为 E6 数值的验证来源。

---

## 2. 必须修正项汇总（供成稿前处理）

| 序号 | 位置 | 问题 | 正确值/处理 |
|------|------|------|-------------|
| M1 | E1 | 「整体准确率约 0.38–0.49」与 Weber-Wulff 原文不符 | 改为「14 款工具最高准确率均低于 80%，仅 5 款超 70%」；「接近随机」改引 van Oijen (2023) |
| M2 | E1 | 「其中 12 款可实际测试」 | 改为「12 款免费工具 + 2 款商业系统，共 14 款均被测试」 |
| M3 | E6 | 「部分检测器对全部 91 篇均判为 AI」为夸大 | 改为「至少一款检测器将 97.8% 的 TOEFL 作文判为 AI」 |
| M4 | E6 | 「61%」精度 | 改为精确值 61.3% |
| M5 | E6 | 「美国本土学生误判率约 5.19%」未获证实 | 标注「待核实」，或改用原文「对美方 8 年级作文近乎完美准确」 |

## 3. 存疑项汇总（成稿须保留 hedge 或标注）

- **E6 的 5.19%**：未在论文可访问正文中证实。
- **E11 Vanderbilt**：官方公告正文未取到，未在线证实。
- **E12 Texas A&M 案例**：仅媒体单一来源，未获官方文件。
- **E9 SynthID 2025-05 日期**：未在线核实。
- **E7 神经多样性**：无大样本研究（笔记已正确标注）。

---

## 4. 工具受限说明（Tool Limitations）

- **`search` 工具**：本次对「Liang 2023 TOEFL 61%」「Weber-Wulff 2023 accuracy 0.38 0.49」等查询**全部返回空结果**。按纪律「同一工具同类错误连续失败 2 次即停止重试」，**未换关键词反复试探**，改用 `browser_check` 直取来源。
- **`browser_check`（真实 Chromium）**：成功渲染并逐字读取以下一手/权威来源正文：
  - PMC10382961（Liang et al. 2023 原文，*Patterns*）—— 确认 61.3%、97.8%、19.8%、7 款检测器、91/88 篇样本。
  - edintegrity.biomedcentral.com（Weber-Wulff et al. 2023 原文）—— 确认 14 款工具、「最高准确率低于 80%」、van Oijen 27.9%。
  - en.wikipedia.org（AI content detection / AI in education / Pangram / Turnitin）—— 确认 Turnitin <1%、Pangram 0.0041%、Washington Post 50%、「not relying solely」。
  - arxiv.org/abs/2303.11156（Sadasivan 摘要）—— 确认递归改写攻击。
  - **失败**：Vanderbilt 官方页（brightspace / news）正文为 JS 动态渲染，未取到正文（DOM 614、正文 2285 字符、9 条 console 错误）；cell.com 全文页被 Cloudflare 拦截（403）。
- **替代方案**：以浏览器直取的一手来源为准逐条比对，未伪造任何数值；无法证实者一律标注「存疑」。
- **验证缺口**：E11、E12、E6 的 5.19%、E9 的 SynthID 日期**未经在线证实**，成稿前须二次核实。

---

## 5. 核查结论（一句话）

`evidence_notes.md` 的**证据分级与验证状态标注方法严谨、诚实，未发现伪造来源**；但存在 **1 处数值误引（E1 的 0.38–0.49）** 与 **1 处表述夸大（E6 的「全部 91 篇」）** 须修正，另有 **5.19%、Vanderbilt、Texas A&M 三处无法在线证实**须保留存疑标注。**修正后可用于成稿，未修正前不得将 E1、E6 的上述数值作为已核实事实引用。**
