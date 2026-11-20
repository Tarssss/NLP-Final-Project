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
5. **推论**：设计与实现必须选择**本环境可真实执行的栈**；确需不可用栈时，设计文档必须显式标注"本环境无法执行，验证降级为 X"并接受该验证缺口，不得声称已验证。
