# 文档类必改项修复报告（fix-report.md）

- 修复人：技术负责人（lead）
- 日期：2026-11
- 依据正本：`qa/review/acceptance-review.md`（SHA-256 `4f87eaa8d85a…`，用 `shared_read` 直读）
- 任务范围：逐条修复**文档与规格类**必改项，引用缺陷编号，同步修订全部相关文档，确保文档与实现一致。
- 原则：**不以「不在写入范围」为由拒修**；文件不在本工作区时用 `shared_read` 核对正本后，
  在本工作区产出修订版并明确交接给文件所有者。

---

## 1. 必改项逐条处置

| 编号 | 严重度 | 缺陷摘要 | 类型 | 所有者 | 本任务处置 | 状态 |
|---|---|---|---|---|---|---|
| MF-01 | High | 空区间 `low_usage_rooms` 返回全部房间 + 5 条误导建议，违背规格 §2.3/§1.1 | 规格+代码 | lead(规格)/dev(代码) | 规格侧：`dashboard-spec.md` §2.3 原则4、§3 M9/M10 补充「无 active 记录返回空数组」；新增 AC7。代码侧：登记为 dev 必改（§10 对齐表） | 规格侧 ✅ 已修 / 代码侧 ⚠️ 待 dev |
| MF-02 | Medium | 规格 §3.1 要求的「全局最繁忙时段（不分星期）」未实现 | 规格+代码 | lead(规格)/dev(代码) | 规格侧：§3.1/§4.3/§4.4 明确 `busiest_slot_global` 字段与结构，新增 D10 决定、AC8。代码侧：登记为 dev 必改 | 规格侧 ✅ 已修 / 代码侧 ⚠️ 待 dev |
| MF-03 | Medium | `ui/test_evidence.md` 验证数值过期（210/169.0/36 vs 实际 216/175.0/37） | 文档 | dev | 本工作区产出修订版 `dev-doc-patches/ui-test_evidence.md`（改为固定区间确定性证据），交接 dev 采纳 | ✅ 已修（待 dev 采纳） |
| MF-04 | Low | 空区间 `notes` 冗余两条 | 代码 | dev | 规格 §4.4 已明确空集说明口径；代码侧登记为 dev 必改 | ⚠️ 待 dev |
| MF-05 | Low | 前端死代码 `$('busiestlot');` | 代码 | dev | 核对正本：`app.js` **已删除**该语句（含注释「MF-05：删除孤立死代码」） | ✅ 已修（dev 已改） |
| MF-06 | Low | 前端用 `innerHTML` 渲染用户数据 | 代码 | dev | 核对正本：`app.js` **已改为** `createElement`+`textContent`（含注释「MF-06」） | ✅ 已修（dev 已改） |
| MF-07 | Low | 热力图全量拉取无范围参数 | 代码/文档 | dev | 已在 `ui/README.md`「已知限制」登记，规格 §10 标注「已登记」 | ✅ 已登记 |
| MF-08 | Low | 前端默认日期用本地时区 | 代码 | dev | 核对正本：`app.js` `isoOffset()` **已改用 UTC**（含注释「MF-08」） | ✅ 已修（dev 已改） |
| MF-09 | Low | M11 建议规则与规格 §3.2 偏差 | 规格+代码 | lead(规格)/dev(代码) | 规格侧：§3.2 登记「简化实现」设计变更并说明理由与升级方向 | 规格侧 ✅ 已修 |

> 说明：MF-05/06/08 经 `shared_read` 直读 dev 正本 `app.js`（SHA-256 `d76464cc1171…`）确认
> **dev 已修复**，本任务无需再改代码，仅需同步文档描述（见 §3）。

---

## 2. 本任务实际修改的文件（本工作区）

| 文件 | 变更 | 对应必改项 |
|---|---|---|
| `docs/dashboard-spec.md` | v1.0 → v1.1：§2.3 原则4 补空集口径；§3 M9/M10 补空集返回空数组；§3.1/§4.3/§4.4 增 `busiest_slot_global`；§3.2 登记 M11 简化实现；§6 增 AC7/AC8；§7 增 D10；§9 同步集成方式；新增 §10 实现对齐状态表 | MF-01/02/09 |
| `design.md` | v1.1 → v1.2：新增 DESIGN_CHANGE-02 变更记录，索引仪表盘文档修订 | MF-01/02/03/09 |
| `dev-doc-patches/ui-test_evidence.md` | 修订版：改为固定区间（显式 from/to）确定性证据，数值可复算、不随日期漂移 | MF-03 |
| `fix-report.md` | 本报告 | 全部 |

---

## 3. 交接给 dev 的文档修订（dev 工作区，本任务不直接写入）

> 本任务工作区隔离，无法直接写 dev 工作区。以下为需 dev 采纳的文档修订，已在本工作区产出
> 修订版正本供 dev 直接替换。

1. **`dev/src/dashboard/ui/test_evidence.md`（MF-03）**：用本工作区
   `dev-doc-patches/ui-test_evidence.md` 替换。要点：默认区间随「今天」滚动导致数值漂移，
   改为**固定区间**（如 `from=2026-10-18&to=2026-11-16`）记录确定性数值，并注明复现命令。
2. **`dev/src/dashboard/ui/README.md`（MF-06 相关）**：`app.js` 已改为
   `createElement`+`textContent`，README 应同步声明该安全约定（当前 README 未提及）。
3. **`dev/src/dashboard/README.md`（§9 集成方式）**：README 称「在 `server.py` 加分支挂载」，
   实际 `serve.py` 用**子类化 Handler** 挂载。建议同步为子类化方式（功能等价，属描述一致性）。

---

## 4. 未完成 / 验证缺口（如实说明）

- **代码类必改项（MF-01/02/04/09 的代码侧）不在本任务写入范围**，本任务仅完成规格侧修订并
  在 `dashboard-spec.md` §10 登记为 dev 必改项。**代码未修复前，交付仍不满足 MF-01（High）**，
  需 dev 修复后由 QA 复验。
- 本任务**未运行代码**（属文档任务），故未对 `aggregation.py` 做端到端复跑；对 dev 正本的
  核对为 `shared_read` 直读源码（MF-05/06/08 已修的证据为源码注释与实现，非运行验证）。
- 未在线验证：无外部依赖，全部为本地文件读写。

---

## 5. 工具受限说明

- 使用工具：`shared_read`（直读 `qa/review/acceptance-review.md`、`dev/src/dashboard/aggregation.py`、
  `dev/src/dashboard/ui/{app.js,index.html,serve.py,README.md,test_evidence.md}`、
  `dev/src/dashboard/{README.md,test_evidence.md}`，全部成功）、`file_tool`（读写本工作区，成功）。
- 无工具失败，无重试。
- 未使用 `browser_check` / `python_interpreter`：本任务为文档修复，无运行验证需求。
