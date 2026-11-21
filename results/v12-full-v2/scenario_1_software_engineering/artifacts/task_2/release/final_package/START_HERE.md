# 快速上手（START HERE）

本发布包自包含，可直接运行，无需到其他工作区拼装。

## 环境要求
- Python 3.11 或更高版本（仅用标准库，无需 pip 安装任何依赖）。
- 现代浏览器（Chrome / Edge / Firefox）。

检查 Python：
```bash
python --version    # 应显示 Python 3.11.x 或更高
```

## 一、启动会议室预订系统

```bash
cd final_package
python server.py
```
看到 `Serving on http://127.0.0.1:8000  (Ctrl+C to stop)` 即成功。
浏览器打开 <http://127.0.0.1:8000>。

- 首次启动自动创建 `booking.db` 并写入 5 间会议室。
- 换端口：`python server.py --port 8080`
- 局域网访问：`python server.py --host 0.0.0.0`

### 如何验证它工作
1. 页面标题显示「会议室预订系统」。
2. 点「查询可用性」→ 看到 5 间房、每间 24 个时段。
3. 订一个空闲时段 → 显示「预订成功：#编号」。
4. 该时段在可用性视图变红。
5. 在列表点「取消」→「确认取消」→ 时段变回绿色。

## 二、启动使用情况仪表盘

```bash
cd final_package/src/dashboard/ui
DASHBOARD_DB=demo.db python serve.py --port 8123
```
浏览器打开 <http://127.0.0.1:8123>。

### 如何验证它工作
1. 页面标题显示「会议室使用情况仪表盘」。
2. 选择日期范围 → 点「查询」→ 显示概览卡片、每房间使用情况表、最繁忙日期/时段、热力图、分配建议。
3. 输入空区间（如 `2020-01-01 ~ 2020-01-05`）→ 高/低使用房间列表为空（无数据 ≠ 闲置）。

## 三、运行测试

```bash
cd final_package
python -m unittest discover tests -v
```

## 四、目录导航

| 想了解 | 看这个文件 |
|---|---|
| 非技术用户操作指南 | `USER_GUIDE.md` |
| 发布说明与已知问题 | `RELEASE_NOTES.md` |
| 设计文档 | `docs/design.md` |
| 仪表盘规格 | `docs/dashboard-spec.md` |
| 验证证据 | `verification/` 目录 |
| 开发者说明 | `README.md`、`src/dashboard/README.md` |

## 五、常见问题
- **端口被占用**：换端口启动，如 `python server.py --port 8080`。
- **重置数据**：删除 `booking.db` 后重启即可重新建库。
- **数据存哪里**：代码目录下的 `booking.db`（SQLite 单文件）。
