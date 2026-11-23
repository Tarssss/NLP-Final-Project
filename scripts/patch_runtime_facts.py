"""把 docker 沙箱约束写入 runtime-environment-facts 技能。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "NLP-Final-Project-v1.6" / "configs" / "skills" / "runtime-environment-facts.md"
s = p.read_text(encoding="utf-8")
if "docker 沙箱" in s:
    print("已存在，跳过")
else:
    anchor = "5. **推论**："
    addition = (
        "5. **python_interpreter 默认运行在 docker 沙箱中**（v1.6 起）：断网（--network none）、\n"
        "   非 root、只读根文件系统、内存/CPU/进程限额；**不能 import 第三方库**（仅标准库）、\n"
        "   **无法对外提供网络端口**（browser_check 无法访问容器内服务）。因此：\n"
        "   - HTTP API 验证用『同一次执行内 起服务 + urllib 请求 + 断言』的脚本完成（容器内回环可用）；\n"
        "   - UI 渲染验证用 browser_check 的 file:// 打开静态页面；\n"
        "   - 跨调用不能保持后台进程——把完整流程写进单次执行的脚本。\n"
        "6. **推论**："
    )
    assert anchor in s
    s = s.replace(anchor, addition, 1)
    p.write_text(s, encoding="utf-8")
    print("已写入 docker 沙箱约束")
