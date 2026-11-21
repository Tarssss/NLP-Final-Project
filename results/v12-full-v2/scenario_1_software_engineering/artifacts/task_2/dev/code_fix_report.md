# 代码类必改项修复报告

- 修复人：dev（软件开发者）
- 日期：2026-11-16
- 依据：`qa/review/acceptance-review.md`（SHA-256 `4f87eaa8d85a…`）必改项清单
- 修复对象正本：`dev/src/dashboard/aggregation.py`、`dev/src/dashboard/ui/app.js`、
  `dev/src/dashboard/ui/index.html`、`dev/tests/test_aggregation.py` 及相关文档

## 修复清单（逐条引用必改项编号）

| 编号 | 严重度 | 修复内容 | 文件 | 验证 |
|---|---|---|---|---|
| **MF-01** | High | 区间内无 active 记录时 `low_usage_rooms` 返回 `[]`，且 `recommendations` 不含 `LOW_UTILIZATION`（无数据 ≠ 闲置，§2.3 原则4） | `aggregation.py` | 单测 `test_empty_range`；真实库 `2020-01-01~2020-01-05` → `low=[]`、recs 仅 `CAPACITY_SUFFICIENT` |
| **MF-02** | Medium | 新增响应字段 `busiest_slot_global`（不分星期，§3.1 末句）；前端新增展示位 | `aggregation.py`、`app.js`、`index.html` | 单测 `test_busiest_slot_global`；真实库复算 `13:30-14:00(26)` 与评审独立复算一致 |
| **MF-03** | Medium | `ui/test_evidence.md` 改为**显式固定区间** `2026-10-18~2026-11-16`，数值确定可复算（216/175.0/37/17.1），不再随「今天」漂移 | `ui/test_evidence.md` | 真实库复算 179+37=216 一致 |
| **MF-04** | Low | 空区间 `notes` 去重，只保留一条语义完整说明；仅当区间有记录但全为 cancelled 时才补 `no active bookings` | `aggregation.py` | 单测 `test_empty_range` 断言 `len(notes)==1` |
| **MF-05** | Low | 删除 `render()` 中孤立死代码 `$('busiestlot');` | `app.js` | 真实 Chromium 渲染 0 console 错误 |
| **MF-06** | Low | 房间表格、高/低使用列表、建议区全部改为 `createElement`+`textContent`，不再用 `innerHTML` 拼接数据 | `app.js` | 真实 Chromium 渲染 0 console 错误；README 登记安全约定 |
| **MF-07** | Low | 已披露限制（热力图全量拉取），保留并在 README 登记 | `ui/README.md` | 文档登记 |
| **MF-08** | Low | 默认日期改用 UTC 计算（`setUTCDate`），避免本地时区与后端 `date.today()` 跨日偏差 | `app.js` | 代码审查 + 渲染验证 |
| **MF-09** | Low | M11 建议规则对齐 §3.2：规则1 增加容量条件（容量 < 平均容量才建议扩容）、规则2 聚合为一条文案、规则4 补充正常态文案 `NORMAL_CANCELLATION` | `aggregation.py` | 单测 `test_recommendations_low_utilization`、`test_high_usage_no_recommendation_when_capacity_sufficient` |

## 验证证据

### 1. 单元测试（回归全绿）
```
python -m unittest discover -s tests -v
Ran 31 tests in 0.295s
OK
```
新增/更新用例：`test_empty_range`（MF-01/MF-04）、`test_busiest_slot_global`（MF-02）、
`test_recommendations_low_utilization`（MF-09）、`test_high_usage_no_recommendation_when_capacity_sufficient`（MF-09）。

### 2. 真实库端到端（demo.db，真实 HTTP）
- 空区间 `GET /api/dashboard?from=2020-01-01&to=2020-01-05`：
  `low_usage_rooms=[]`、`recommendations=['CAPACITY_SUFFICIENT']`、`notes` 1 条 → MF-01/MF-04 通过。
- 固定区间 `2026-10-18~2026-11-16`：`total=216`、`hours=175.0`、`cancel=37`、`rate=17.1`、
  `busiest_slot_global={'start':'13:30','end':'14:00','count':26}` → MF-02 通过，与评审独立复算一致。

### 3. 真实 Chromium 渲染（browser_check）
- 全量视图 / 空区间视图 / 探针视图均 **0 console 错误**。
- 截图：`screenshots/dashboard-ui-fixed.png`、`screenshots/dashboard-ui-empty-fixed.png`、
  `screenshots/dashboard-ui-probe-fixed.png`、`screenshots/dashboard-ui-probe2-fixed.png`。

## 未修复 / 遗留说明

- MF-07（热力图全量拉取）按评审验收标准「登记为已知限制即可放行」处理，未改代码。
- 未覆盖：多浏览器兼容性（仅 Chromium）、大数据量性能压测。

## 工具受限说明

- 首次启动 `serve.py` 误用 `PORT` 环境变量（实际用 `--port` 参数），报连接拒绝；
  改用 `--port` 后成功，未重试原路径。
- 全部验证均在 Python 3.11 + 真实 Chromium 环境真实执行，无等价复算替代。
