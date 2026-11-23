"""Owner-applied, hash-checked revisions of existing canonical text artifacts.

Reviewers propose a bounded replacement; only the named owner may apply it.
The neutral revision store is outside agent workspaces. File-tool and import
writes share the same fail-fast lock. This is a cooperative tool boundary,
not an OS sandbox against arbitrary local Python or external processes.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import tempfile
from typing import Any, Iterator
from uuid import uuid4

from pydantic import Field

from .artifact_integrity import read_snapshot, resolve_agent_root
from .file_import import FileImportTool
from .file_tool import FileTool
from .tool import Tool
from ..utils.workspace import AgentWorkspace

MAX_REVISION_BYTES = 500_000
MAX_REPLACEMENT_CHARS = 100_000
_NAME = re.compile(r"[A-Za-z0-9_-]+")
_HASH = re.compile(r"[0-9a-f]{64}")
_ID = re.compile(r"[0-9a-f]{32}")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_store(root: Path) -> Path:
    root = Path(root)
    if root.is_symlink():
        raise ValueError("Revision store cannot be a symlink")
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def _atomic_bytes(path: Path, content: bytes) -> None:
    """Replace one file without exposing partial content to readers."""
    descriptor, temporary = tempfile.mkstemp(prefix=".revision-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            os.chmod(temporary, path.stat().st_mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _save(path: Path, record: dict[str, Any]) -> None:
    _atomic_bytes(path, json.dumps(record, ensure_ascii=False, indent=2).encode("utf-8"))


@contextmanager
def artifact_lock(store_root: Path, target: Path) -> Iterator[None]:
    """Cross-instance/process lock; stale locks fail closed, never auto-stolen."""
    store = _safe_store(store_root)
    locks = store / "locks"
    if locks.is_symlink():
        raise ValueError("Revision locks cannot be a symlink")
    locks.mkdir(exist_ok=True)
    key = _digest(os.path.normcase(str(target.resolve())).encode("utf-8"))
    lock = locks / f"{key}.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("Canonical file is busy; reread its hash and retry later") from exc
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump({"pid": os.getpid(), "created_at": _now()}, stream)
        yield
    finally:
        lock.unlink(missing_ok=True)


class RevisionAwareFileTool(FileTool):
    """Preserve the file_tool API while serializing canonical mutations."""

    revision_store: Path

    def run(self, **kwargs: Any) -> Any:
        if kwargs.get("mode", "read") == "read":
            return super().run(**kwargs)
        target = AgentWorkspace(root=self.workspace).resolve(kwargs["path"])
        with artifact_lock(self.revision_store, target):
            return super().run(**kwargs)


class RevisionAwareFileImportTool(FileImportTool):
    """Keep imports into an owner's directory from racing its revisions."""

    revision_store: Path

    def run(self, **kwargs: Any) -> Any:
        target = AgentWorkspace(root=self.workspace).resolve(kwargs["dest"])
        with artifact_lock(self.revision_store, target):
            return super().run(**kwargs)


class CanonicalRevisionTool(Tool):
    name: str = "canonical_revision"
    description: str = (
        "Revise an existing canonical file through its named owner. propose records one unique "
        "old/new text replacement using the SHA-256 obtained from shared_read; it does not write "
        "another agent's workspace. list/read inspect proposals. Only the file's owner may apply "
        "a proposal; apply checks the original hash again and records responsibility and version."
    )
    inputs: dict[str, dict[str, Any]] = {
        "mode": {"type": "string", "enum": ["propose", "list", "read", "apply"]},
        "owner": {"type": "string", "description": "Existing team member that owns the file"},
        "path": {"type": "string", "description": "Existing file relative to its owner's workspace"},
        "expected_sha256": {"type": "string", "description": "Full current SHA-256 from shared_read"},
        "old": {"type": "string", "description": "Nonempty text appearing exactly once in the original"},
        "new": {"type": "string", "description": "Replacement text, at most 100000 characters"},
        "reason": {"type": "string", "description": "Concrete defect or requested change"},
        "revision_id": {"type": "string", "description": "Proposal ID returned by propose/list"},
    }
    required: list[str] | None = ["mode"]
    actor: str
    team_members: list[str] = Field(default_factory=list)
    workspaces_root: Path
    revision_store: Path

    def approval_action(self, args: dict[str, Any]) -> str:
        # Preserve the existing policy's medium-risk write audit category.
        operation = {"propose": "write", "apply": "update"}.get(args.get("mode"), args.get("mode", ""))
        return f"{self.name}.{operation}"

    def _member(self, name: str) -> str:
        if (not isinstance(name, str) or not _NAME.fullmatch(name)
                or PureWindowsPath(name).is_reserved() or name not in self.team_members):
            raise ValueError("Owner/actor must be a configured team member")
        return name

    def _target(self, owner: str, relative: str) -> tuple[Path, str]:
        owner = self._member(owner)
        if not isinstance(relative, str) or not relative or PureWindowsPath(relative).drive:
            raise ValueError("A nonempty relative canonical path is required")
        parts = relative.replace("\\", "/").split("/")
        if any(p in {"", ".", ".."} or ":" in p or p.endswith((".", " "))
               or PureWindowsPath(p).is_reserved() for p in parts):
            raise ValueError("Canonical path cannot escape or alias its owner's workspace")
        root = self.workspaces_root.resolve()
        base = root / owner
        if (base.is_symlink() or getattr(base, "is_junction", lambda: False)()
                or not base.is_dir()):
            raise ValueError("Owner workspace must already exist and cannot be a symlink")
        base = resolve_agent_root(root, owner)
        target = base
        for part in parts:
            target = target / part
            if target.is_symlink() or getattr(target, "is_junction", lambda: False)():
                raise ValueError("Canonical paths cannot contain symlinks or junctions")
        if not target.resolve().is_relative_to(base.resolve()):
            raise ValueError("Canonical path escapes its owner's workspace")
        if not target.is_file() or target.stat().st_nlink != 1:
            raise ValueError("Canonical target must be an existing regular file without hard links")
        if target.suffix.lower() in {".pdf", ".doc", ".docx", ".ppt", ".pptx"}:
            raise ValueError("Canonical revisions support plain-text artifacts only")
        return target, "/".join(parts)

    def _records_dir(self) -> Path:
        store = _safe_store(self.revision_store)
        records = store / "requests"
        if records.is_symlink():
            raise ValueError("Revision requests cannot be a symlink")
        records.mkdir(exist_ok=True)
        return records

    def _record_path(self, revision_id: str) -> Path:
        if not isinstance(revision_id, str) or not _ID.fullmatch(revision_id):
            raise ValueError("Invalid revision_id")
        path = self._records_dir() / f"{revision_id}.json"
        if path.is_symlink():
            raise ValueError("Revision records cannot be symlinks")
        return path

    def _read_record(self, revision_id: str) -> dict[str, Any]:
        path = self._record_path(revision_id)
        if not path.is_file():
            raise ValueError("Unknown revision_id")
        if path.stat().st_size > MAX_REVISION_BYTES * 2:
            raise ValueError("Revision record exceeds size limit")
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("revision_id") != revision_id:
            raise ValueError("Revision record identity does not match its filename")
        self._member(record["owner"])
        self._member(record["proposed_by"])
        return record

    @staticmethod
    def _content(target: Path) -> bytes:
        if target.stat().st_size > MAX_REVISION_BYTES:
            raise ValueError("Canonical file exceeds 500000-byte limit")
        data, _ = read_snapshot(target, MAX_REVISION_BYTES)
        data.decode("utf-8")
        if b"\x00" in data:
            raise ValueError("Canonical file must be UTF-8 text")
        return data

    @staticmethod
    def _replacement(data: bytes, old: str, new: str) -> bytes:
        if not isinstance(old, str) or not old or not isinstance(new, str):
            raise ValueError("propose needs nonempty old text and string new text")
        if max(len(old), len(new)) > MAX_REPLACEMENT_CHARS or "\x00" in old + new:
            raise ValueError("Replacement exceeds the allowed text scope")
        text = data.decode("utf-8")
        if text.count(old) != 1:
            raise ValueError("old text must occur exactly once; use a more precise context")
        changed = text.replace(old, new, 1).encode("utf-8")
        if changed == data or len(changed) > MAX_REVISION_BYTES:
            raise ValueError("Replacement must change the file and remain within size limit")
        return changed

    def run(self, **kwargs: Any) -> Any:
        self._member(self.actor)
        mode = kwargs.get("mode")
        if mode == "propose":
            return self._propose(kwargs)
        if mode == "apply":
            return self._apply(kwargs.get("revision_id", ""))
        if mode == "read":
            return self._read_record(kwargs.get("revision_id", ""))
        if mode == "list":
            owner = self._member(kwargs.get("owner", self.actor))
            records = []
            for path in sorted(self._records_dir().glob("*.json")):
                record = self._read_record(path.stem)
                if record["owner"] == owner:
                    records.append({k: v for k, v in record.items() if k not in {"old", "new"}})
            return {"owner": owner, "revisions": records}
        raise ValueError("Unknown canonical revision mode")

    def _propose(self, args: dict[str, Any]) -> dict[str, Any]:
        owner = args.get("owner", "")
        target, relative = self._target(owner, args.get("path", ""))
        expected = args.get("expected_sha256", "")
        if not isinstance(expected, str) or not _HASH.fullmatch(expected):
            raise ValueError("expected_sha256 must be a complete lowercase SHA-256")
        reason = args.get("reason", "")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 4000:
            raise ValueError("A concrete reason of 1 to 4000 characters is required")
        with artifact_lock(self.revision_store, target):
            target, _ = self._target(owner, relative)
            data = self._content(target)
            if _digest(data) != expected:
                raise ValueError("Stale canonical SHA-256; reread the owner's current original")
            changed = self._replacement(data, args.get("old"), args.get("new"))
            revision_id = uuid4().hex
            record = {"revision_id": revision_id, "owner": owner, "path": relative,
                      "proposed_by": self.actor, "created_at": _now(), "reason": reason,
                      "expected_sha256": expected, "proposed_sha256": _digest(changed),
                      "old": args["old"], "new": args["new"], "status": "pending"}
            _save(self._record_path(revision_id), record)
        return {k: v for k, v in record.items() if k not in {"old", "new"}}

    def _apply(self, revision_id: str) -> dict[str, Any]:
        record = self._read_record(revision_id)
        if self.actor != record["owner"]:
            raise ValueError("Only the named canonical owner may apply this revision")
        target, relative = self._target(record["owner"], record["path"])
        with artifact_lock(self.revision_store, target):
            record = self._read_record(revision_id)
            if record["status"] not in {"pending", "applying"}:
                raise ValueError("Revision has already been applied")
            target, _ = self._target(record["owner"], relative)
            data = self._content(target)
            current = _digest(data)
            # A prepared record is durable before replacing the original. If a
            # crash occurred immediately after replacement, the owner can safely
            # complete the same transaction without applying the edit twice.
            recovered = record["status"] == "applying" and current == record["proposed_sha256"]
            if not recovered and current != record["expected_sha256"]:
                raise ValueError("Stale canonical SHA-256; original changed, nothing overwritten")
            if not recovered:
                changed = self._replacement(data, record["old"], record["new"])
                if _digest(changed) != record["proposed_sha256"]:
                    raise ValueError("Revision payload does not match its recorded hash")
                if record["status"] == "pending":
                    previous = self.run(mode="list", owner=record["owner"])["revisions"]
                    version = max((r.get("revision_version", 0) for r in previous
                                   if r["path"] == relative), default=0) + 1
                    record.update(status="applying", revision_version=version,
                                  applied_by=self.actor, prepared_at=_now())
                    _save(self._record_path(revision_id), record)
                # Recheck immediately before replacement as well as under the
                # cooperative lock. External Python is not an OS sandbox.
                if _digest(self._content(target)) != record["expected_sha256"]:
                    raise ValueError("Original changed before commit; nothing overwritten")
                _atomic_bytes(target, changed)
            record.update(status="applied", applied_by=self.actor, applied_at=_now(),
                          before_sha256=record["expected_sha256"],
                          after_sha256=record["proposed_sha256"])
            _save(self._record_path(revision_id), record)
            superseded = self._supersede_stale(record["owner"], relative, revision_id)
        result = {k: v for k, v in record.items() if k not in {"old", "new"}}
        result["superseded_pending"] = superseded
        return result

    def _supersede_stale(self, owner: str, relative: str, applied_id: str) -> list[str]:
        """apply 成功后，同 owner+path 的其余 pending 提案一律标记 superseded。

        机械规则（防 stale 提案堆积）：正本内容已变更，针对旧 expected_sha256 的其余
        pending 提案不再可盲目应用；所有者需针对新正本重新提出修订（实测教训：同文件
        多条提案共享 expected_sha256，apply 一个后其余全部 stale，4 条旧提案堆积到签发）。
        """
        superseded = []
        for path in sorted(self._records_dir().glob("*.json")):
            record = self._read_record(path.stem)
            if (record["revision_id"] != applied_id and record["owner"] == owner
                    and record["path"] == relative and record["status"] == "pending"):
                record["status"] = "superseded"
                record["superseded_by"] = applied_id
                record["superseded_at"] = _now()
                _save(self._record_path(record["revision_id"]), record)
                superseded.append(record["revision_id"])
        return superseded
