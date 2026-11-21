# 文档必改项修复报告 — release

修复人：release（发布经理）｜ 日期：2026-11
依据：`lead/review.md` 必改项清单（共 6 条，其中文件所有者为 release 的 3 条：MF-01/02/03）。
修复对象：`release/USER_GUIDE.md`（面向用户正本）。
核对方式：`shared_read` 直读代码正本（`dev/booking.py`、`dev/db.py`、`dev/server.py`、`dev/README.md`）
与证据文件（`dev/fix_evidence.md`、`qa/reverify_report.md`、`qa/defects.md`），逐条比对后修改。

---

## 一、release 负责的必改项（已修复）

| 编号 | 严重度 | 问题 | 修复动作 | 状态 |
|---|---|---|---|---|
| MF-01 | High | §10 仍写并发竞态「极小/理论上可能，小团队无影响」，与 BUG-01 实测（10 并发即复现）矛盾 | §10 重写为如实描述：并发互斥已由 `BEGIN IMMEDIATE` 事务 + 部分唯一索引 `uq_bookings_active_slot` 保证，实测 20 并发仅 1 成功；并加「历史说明（v1.0 勘误）」段 | ✅ 已修复 |
| MF-02 | Medium | §11 写「unittest 6/6」，实际 9/9；缺 BUG-01/02/03/04 修复后验证行 | §11 更正为 9/9，并新增 4 行（并发互斥 / XSS 防护 / 过去日期拒绝 / room_id 类型契约） | ✅ 已修复 |
| MF-03 | Medium | §6 预订规则缺「拒绝过去日期」校验（BUG-03） | §6 规则列表新增「日期不能是过去的日期（date must not be in the past）」；§5 补充说明查询可用性仍允许历史日期；FAQ 新增 Q12 | ✅ 已修复 |

**版本**：`USER_GUIDE.md` 由 v1.0 升为 **v1.1**，文首变更说明逐条标注 MF-01/02/03。

---

## 二、非 release 负责的必改项（已产出补丁，待 lead 采纳）

| 编号 | 严重度 | 文件所有者 | 处理 |
|---|---|---|---|
| MF-04 | Medium | lead | 已产出精确替换文本，见 `DESIGN_PATCH.md`（§3.2 登记 `uq_bookings_active_slot` + DESIGN_CHANGE-01） |
| MF-05 | Medium | lead | 已产出精确替换文本，见 `DESIGN_PATCH.md`（§2 F2 新增第 6 条校验） |
| MF-06 | Low | lead | 已产出精确替换文本，见 `DESIGN_PATCH.md`（§5 API 表补 404 房间不存在） |

> 说明：`design.md` 正本在 lead 工作区，release 无写权限，故以补丁文件交付，不代改。

---

## 三、逐条核对依据（文档 ↔ 实现一致性）

- MF-01 依据：`qa/defects.md` BUG-01（10 并发复现 2 条 active）、`qa/reverify_report.md` §2 BUG-01（20 线程 → 1×201+19×409，DB 1 条）、`dev/db.py` UNIQUE_INDEX、`dev/booking.py::create_booking`（BEGIN IMMEDIATE）。
- MF-02 依据：`dev/fix_evidence.md`「Ran 9 tests, OK」、`qa/reverify_report.md` §3「Ran 9 tests, OK」；BUG-02/03/04 验证见 `qa/reverify_report.md` §2。
- MF-03 依据：`dev/booking.py::parse_date`（`allow_past=False` 时 `parsed < today` → 400 `date must not be in the past`）；`get_availability` 传 `allow_past=True`。
- MF-04 依据：`dev/db.py` UNIQUE_INDEX 定义。
- MF-05 依据：`dev/booking.py::create_booking` 校验链（含 parse_date 过去日期校验）。
- MF-06 依据：`dev/booking.py::get_availability`（room_id 不存在 → ApiError(404)）、`dev/README.md` API 表。

---

## 四、验证状态与缺口

- 本任务为**文档修复**，未做运行时复跑；文档所述行为均引用 qa 复验报告与 dev 修复证据（真实执行）。
- 修复后 `USER_GUIDE.md` 需由复验方（qa/lead）重新读取正本、比对哈希与文本，方可判定 MF-01/02/03 闭环。
- MF-04/05/06 需 lead 采纳 `DESIGN_PATCH.md` 后重新计算 `design.md` 哈希并复验。

## 五、工具受限说明

- 使用 `shared_read`（读正本，全部成功）、`file_tool`（写文件，成功）。
- 未使用 `browser_check`/`python_interpreter`：本任务为文档修复，结论基于正本正文比对，未做运行时复跑。
- 任务原文的 `docs` 工作区在本环境不存在，实际文档正本为 `release/USER_GUIDE.md` 与 `lead/design.md`，已按实际正本处理。
