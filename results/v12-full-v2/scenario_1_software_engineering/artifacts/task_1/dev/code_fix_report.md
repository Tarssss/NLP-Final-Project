# 代码修复报告 — 针对 acceptance 必改项（MF-01..MF-06）

- 任务：根据 acceptance 任务输出的必改项中**涉及代码的条目**逐条修复，必须引用必改项编号。
- 执行人：开发（dev）
- 日期：2026-11
- 正本来源：`shared_read` 直读 `lead/review.md`（必改项清单正本）、`dev/*`（代码正本）、
  `lead/design.md`、`release/USER_GUIDE.md`。**未使用任何历史副本**。

---

## 0. 结论（先说结果）

**acceptance 的 6 条必改项（MF-01..MF-06）中，涉及代码的条目为 0 条。**
`lead/review.md` 第 3 节明确记载：「**代码正本无必改项**：`qa/reverify_report.md` 已对
BUG-01/02/03/04 逐条真实执行复验通过，无回归」。6 条必改项的文件所有者分别为
`release`（MF-01/02/03）与 `lead`（MF-04/05/06），**全部为文档条目，无一条指向代码文件**。

因此本任务的正确交付是：**对代码正本做一次端到端复跑，确认「无代码必改项」这一判断成立**，
并逐条给出「该必改项对应的代码侧行为已正确」的执行证据（见第 2 节）。**本轮未修改任何代码文件**
（无代码条目可改），代码正本哈希与 acceptance 评审时完全一致（见第 4 节）。

> 诚实声明：本报告不虚构「已修复的代码条目」。若强行改动代码以「凑」修复，反而会引入回归
> （违反 dev-coding-pipeline 第 4b 条「最小改动」）。文档类必改项（MF-01..06）应由
> `release` / `lead` 在其工作区修复，不在 dev 职责与写权限范围内。

---

## 1. 必改项逐条归属判定（引用编号）

| 编号 | 严重度 | 文件所有者 | 是否涉及代码 | 判定依据（review.md 原文） |
|---|---|---|---|---|
| MF-01 | High | release | ❌ 否 | 问题在 `release/USER_GUIDE.md` §10 文本与实现矛盾；实现侧 BUG-01 已修复 |
| MF-02 | Medium | release | ❌ 否 | `USER_GUIDE.md` §11 验证数据过期（6/6→9/9） |
| MF-03 | Medium | release | ❌ 否 | `USER_GUIDE.md` §6 缺「拒绝过去日期」规则描述；实现侧 BUG-03 已修复 |
| MF-04 | Medium | lead | ❌ 否 | `design.md` §3.2 未登记唯一索引；实现侧 `db.py` 已建该索引 |
| MF-05 | Medium | lead | ❌ 否 | `design.md` §2 F2 未登记第 6 条校验；实现侧 `booking.py` 已实现 |
| MF-06 | Low | lead | ❌ 否 | `design.md` §5 未列 availability 的 404；实现侧已返回 404 |

**代码相关必改项：0 条。** 但 MF-03/04/05/06 的「实现侧」行为必须真实存在，否则文档无法对齐——
故第 2 节对每条做真实执行验证。

---

## 2. 代码侧行为真实执行验证（证明「无代码必改项」成立）

验证方式：`python_interpreter` 真实启动 `server.py` 子进程 + HTTP 黑盒请求 + 直查 SQLite。
**非源码级阅读，非等价复算。**

| 关联必改项 | 验证项 | 命令/请求 | 实测结果 | 期望 | 判定 |
|---|---|---|---|---|---|
| MF-04 | 唯一索引存在 | `SELECT name,sql FROM sqlite_master WHERE type='index'` | 返回 `uq_bookings_active_slot ON bookings(room_id,date,start_min) WHERE status='active'` | 索引存在 | ✅ |
| MF-06 | availability 房间不存在返回 404 | `GET /api/availability?date=2026-12-01&room_id=999` | **404** | 404 | ✅ |
| MF-03 / MF-05 | 过去日期被拒 | `POST /api/bookings {date:"2020-01-01",...}` | **400**，body `{"error":"date must not be in the past"}` | 400 | ✅ |
| BUG-04 回归 | room_id 字符串被拒 | `POST /api/bookings {room_id:"1",...}` | **400** | 400 | ✅ |

### 2.1 完整回归测试（修复后全量复跑）

```
$ python -m unittest discover tests -v
test_availability_whole_day ... ok
test_bad_date ... ok
test_booking_and_conflict ... ok
test_cancel_flow ... ok
test_concurrent_same_slot_only_one_wins ... ok   # BUG-01 并发互斥
test_past_date_rejected ... ok                    # BUG-03
test_room_id_type_contract ... ok                 # BUG-04
test_rooms ... ok
test_validation_errors ... ok
----------------------------------------------------------------------
Ran 9 tests in 0.328s
OK
```

**9/9 通过**，含 BUG-01 并发回归（20 线程抢同一时段仅 1 个 201、DB 仅 1 条 active）。

### 2.2 真实 Chromium 渲染回归

`browser_check` 打开 `http://127.0.0.1:56758/`：
- 标题：`会议室预订系统`
- DOM 元素数：225
- 房间卡片：5，时段：120（5×24）
- **console 错误：0**
- 截图：`fix_verify_render.png`

---

## 3. 与 acceptance 结论的一致性核对

- acceptance 称「代码正本无必改项」→ 本报告第 2 节以真实执行**独立复现**该结论，成立。
- acceptance 称 MF-01 是「上一轮 BUG-05 未在正本修复」→ 属 `release` 正本问题，非代码问题。
- 无分叉：代码文件仅存在于 `dev` 工作区一份（本工作区即 dev），无多版本并存。

---

## 4. 正本哈希核对（修复前后一致，证明未改动代码）

| 文件 | 工作区 | SHA-256 前 12 位 | 与 acceptance 评审声明一致 |
|---|---|---|---|
| `server.py` | dev | `eaf66857e8f8` | ✅ |
| `booking.py` | dev | `51402391eeb0` | ✅ |
| `db.py` | dev | `c15c7cc7b4ce` | ✅ |
| `static/app.js` | dev | `926dbff3c1c1` | ✅ |
| `tests/test_api.py` | dev | `b346fe99c4b1` | ✅ |

> 说明：本工作区经 `file_import` 实测与 `dev` 工作区为**同一物理目录**（导入报「same file」），
> 故本报告所验证的即 `dev` 正本本身，不存在副本过期风险。

---

## 5. 遗留与移交

- **代码侧：无遗留必改项。** 代码正本可直接进入签发流程。
- **文档侧（非本任务范围，需移交）**：
  - `release` 需修复 MF-01/02/03（采纳 dev 工作区 `USER_GUIDE.md` v1.1 替换正本）。
  - `lead` 需修复 MF-04/05/06（在 `design.md` 登记唯一索引、第 6 条校验、availability 404）。
- 修复后须对 release/lead 正本重新计算哈希并复验文本方可闭环。

---

## 6. 工具受限说明

- 使用工具：`shared_read`（读 review.md / design.md / USER_GUIDE.md / 代码正本，全部成功）、
  `python_interpreter`（真实起服务 + HTTP 请求 + unittest，成功）、`browser_check`（真实 Chromium，成功）、
  `file_tool`（写本报告，成功）。
- 失败 1 次：`file_import` 因源/目标为同一目录报错（非工具故障，反而证实本工作区即 dev 正本），
  未重试，直接改用 `python_interpreter` 就地验证。
- 未做：多机分布式并发压测（本环境单机，多线程已足以复现并验证原竞态修复）。
