from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import uuid
from pathlib import Path
from typing import Any, Literal

from .tool import Tool


def run_bounded(command: list[str], cwd: Path, timeout: float, output_limit: int = 32768) -> dict[str, Any]:
    """Drain output continuously, retaining a bounded prefix; terminate on timeout."""
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "SYSTEMDRIVE", "COMSPEC", "LANG"}
    env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    options: dict[str, Any] = {}
    if os.name == "nt":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **options)
    chunks: list[bytes] = []
    retained = 0
    total = 0

    def drain() -> None:
        nonlocal retained, total
        assert process.stdout is not None
        try:
            while data := process.stdout.read(4096):
                total += len(data)
                take = min(len(data), max(0, output_limit - retained))
                if take:
                    chunks.append(data[:take])
                    retained += take
        finally:
            process.stdout.close()

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    timed_out = False
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=subprocess.CREATE_NO_WINDOW, timeout=10, check=False)
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if process.poll() is None:
            process.kill()
        process.wait(timeout=10)
    reader.join(timeout=2)
    output = b"".join(chunks).decode("utf-8", errors="replace")
    if timed_out:
        output += f"\nExecution timed out after {timeout:g}s."
    return {"returncode": 124 if timed_out else process.returncode, "output": output,
            "timed_out": timed_out, "truncated": total > output_limit}


class PythonInterpreter(Tool):
    """Local mode runs trusted code as the current user, not a security sandbox.

    Docker mode requires a daemon and pre-pulled image. It restricts network,
    capabilities and resources and fails closed if Docker is absent.
    """

    name: str = "python_interpreter"
    description: str = "Execute Python in this agent's directory; return exit code and bounded output."
    inputs: dict[str, dict[str, Any]] = {
        "code": {"type": "string", "description": "Python source code"},
        "timeout": {"type": "number", "minimum": 0.1, "maximum": 60},
    }
    required: list[str] | None = ["code"]
    workspace: Path = Path("workspaces/default")
    execution_mode: Literal["local", "docker"] = "local"
    docker_image: str = "python:3.11-slim"
    max_timeout: float = 60
    output_limit: int = 32768

    def run(self, **kwargs: Any) -> Any:
        code = kwargs["code"]
        if not isinstance(code, str):
            raise ValueError("code must be a string")
        timeout = float(kwargs.get("timeout", 10))
        if not 0 < timeout <= self.max_timeout:
            raise ValueError(f"timeout must be in (0, {self.max_timeout}]")
        self.workspace.mkdir(parents=True, exist_ok=True)
        container = f"nlp-agent-{uuid.uuid4().hex}"
        if self.execution_mode == "docker":
            # 以宿主用户身份运行（非 root、cap-drop ALL）：容器内写入与宿主
            # file_tool 的文件归属一致，避免跨 uid 的权限交错。
            uid = os.getuid() if hasattr(os, "getuid") else 0
            gid = os.getgid() if hasattr(os, "getgid") else 0
            command = ["docker", "run", "--rm", "--pull", "never", "--name", container,
                       "--network", "none", "--memory", "256m", "--cpus", "1", "--pids-limit", "64",
                       "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only",
                       "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m", "--user", f"{uid}:{gid}",
                       "--volume", f"{self.workspace.resolve()}:/workspace:rw", "--workdir", "/workspace",
                       self.docker_image, "python", "-I", "-X", "utf8", "-c", code]
        else:
            command = [sys.executable, "-I", "-X", "utf8", "-c", code]
        result = run_bounded(command, self.workspace.resolve(), timeout, self.output_limit)
        if self.execution_mode == "docker" and result["timed_out"]:
            run_bounded(["docker", "rm", "--force", container], self.workspace.resolve(), 10, 1024)
        return {**result, "execution_mode": self.execution_mode}
