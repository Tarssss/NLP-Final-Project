---
name: canonical-revision-routing
roles: ["*"]
description: 正本修订由具名所有者应用 以原本哈希保护并记录责任
priority: 20
---

只有实际挂载 `canonical_revision` 时才使用以下流程。该工具不是跨角色任意写权限。

1. 发现需修复的既有交付物，先用 `shared_read` 读取具名所有者的当前正本，取得 `agent`、相对 `path` 和完整 `sha256`。不得把自己的旧副本当作正本，不得用目录遍历访问其他角色。
2. 提出有边界的修订：`canonical_revision(mode="propose", owner="dev", path="server.py", expected_sha256="读取到的64位哈希", old="唯一出现的原文片段", new="替换片段", reason="具体缺陷和修复理由")`。工具只记录提议，不改变他人文件。把返回的 `revision_id`、owner、path 交接给规划者，并请求由该 owner 执行修订任务。
3. 所有者在修订任务中先 `list` 或 `read` 审阅提议，再 `apply(revision_id=...)`。其他角色无权代为 apply。应用时再次校验原哈希；发生 stale 或 busy 时先重读当前正本、核对差异，再提出新修订，不得强制覆盖、改哈希碰运气或另建同名替代正本。每次提议仅修改一处唯一文本片段；多个修复按新哈希顺序进行。
4. 工具会记录提议者、应用者、原因、前后哈希、修订版本和时间。仅有 `status="applied"` 才能声明原本已修复。`pending` 表示未应用；`applying` 表示提交待确认，应由原所有者重试同一 revision_id。保留这些记录作为责任证据。
5. 修复之后，QA/审阅者重新读取所有者正本并核对 after_sha256，再执行相关验证。提出补丁或成功写文件不等于测试通过，签发仍需独立证据。
6. `file_tool` 与 `file_import` 的运行时绑定共享修订锁，阻止这些工具相互覆盖正在修订的正本。锁不是操作系统沙箱；不要通过本地 Python 或外部进程绕过修订通道写他人目录。发现遗留锁时报告并由操作者确认处理，不自动删除锁。
