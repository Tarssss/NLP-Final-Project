---
name: runtime-environment-facts
roles: ["*"]
description: 本执行环境的可用运行时事实：设计必须选可真实执行的栈
priority: 9
---

设计与实现前必须知道的本环境事实（选错栈 = 交付物永远无法真实执行，实测中 Node.js 后端从未运行过、全部正确性靠"等价复算"被判 NOT PASS）：

1. **可用运行时**：Python 3.11（python_interpreter 真实执行）；真实 Chromium（browser_check，可渲染/截图/console/localStorage）。
2. **不可用**：Node.js / npm（本机未安装）、Docker、任何需要独立安装的数据库服务。
3. **数据持久化选项**：Python `sqlite3`（标准库，真实可执行）或文件 JSON——设计后端/存储层时从这里选。
4. **Web 服务选项**：Python `http.server` / 标准库手写 WSGI 即可承载小型 API（无需框架依赖）。
5. **python_interpreter 默认运行在 docker 沙箱中**（v1.6 起）：断网（--network none）、
   非 root、只读根文件系统、内存/CPU/进程限额；**不能 import 第三方库**（仅标准库）、
   **无法对外提供网络端口**（browser_check 无法访问容器内服务）。因此：
   - HTTP API 验证用『同一次执行内 起服务 + urllib 请求 + 断言』的脚本完成（容器内回环可用）；
   - UI 渲染验证用 browser_check 的 file:// 打开静态页面；
   - 跨调用不能保持后台进程——把完整流程写进单次执行的脚本。
6. **推论**：设计与实现必须选择**本环境可真实执行的栈**；确需不可用栈时，设计文档必须显式标注"本环境无法执行，验证降级为 X"并接受该验证缺口，不得声称已验证。
