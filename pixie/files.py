"""Safe file operations for PIXIE, jailed inside one workspace folder."""
import logging
import os
import re
import shutil
import time
from pathlib import Path

from . import config

log = logging.getLogger("pixie.files")

MAX_READ_CHARS = 20000
TRASH_DIRNAME = ".trash"


def _root() -> Path:
    return Path(config.WORKSPACE_DIR).expanduser().resolve()


def ensure_workspace() -> Path:
    root = _root()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _safe(rel_path: str) -> Path:
    root = _root()
    rel_path = (rel_path or "").strip().replace("\\", "/").lstrip("/")
    if rel_path in ("", "."):
        return root
    if re.match(r"^[A-Za-z]:", rel_path) or rel_path.startswith("//"):
        raise ValueError(f"absolute paths are not allowed: {rel_path}")
    if any(part == ".." for part in rel_path.split("/")):
        raise ValueError(f"parent traversal is not allowed: {rel_path}")
    p = (root / rel_path).resolve()
    if p != root and root not in p.parents:
        raise ValueError(f"path escapes the workspace: {rel_path}")
    return p


def list_files(subdir: str = "") -> str:
    root = ensure_workspace()
    target = _safe(subdir)
    entries = []
    for item in sorted(target.iterdir()):
        if item.name == TRASH_DIRNAME:
            continue
        kind = "dir" if item.is_dir() else "file"
        size = item.stat().st_size if item.is_file() else ""
        entries.append(f"{kind}: {item.name}" + (f" ({size} bytes)" if size != "" else ""))
    if not entries:
        return "Empty."
    return "\n".join(entries)


def read_file(rel_path: str) -> str:
    p = _safe(rel_path)
    if not p.is_file():
        raise FileNotFoundError(f"not a file: {rel_path}")
    text = p.read_text(encoding="utf-8", errors="replace")
    if len(text) > MAX_READ_CHARS:
        return text[:MAX_READ_CHARS] + f"\n...[truncated, {p.stat().st_size} bytes total]"
    return text


def write_file(rel_path: str, content: str) -> str:
    p = _safe(rel_path)
    if p == _root():
        raise ValueError("a file name is required")
    p.parent.mkdir(parents=True, exist_ok=True)
    existed = p.exists()
    p.write_text(content, encoding="utf-8")
    action = "overwrote" if existed else "created"
    return f"{action} {p} ({len(content)} chars)"


def delete_file(rel_path: str) -> str:
    root = ensure_workspace()
    p = _safe(rel_path)
    if p == root:
        raise ValueError("cannot delete the workspace itself")
    if not p.exists():
        raise FileNotFoundError(f"not found: {rel_path}")
    trash = root / TRASH_DIRNAME
    trash.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = trash / f"{p.name}.{stamp}"
    shutil.move(str(p), str(dest))
    return f"moved '{rel_path}' to trash (recoverable at {dest})"


def restore_latest(rel_path: str) -> str:
    root = _root()
    p = _safe(rel_path)
    matches = sorted((root / TRASH_DIRNAME).glob(f"{p.name}.*")) if (root / TRASH_DIRNAME).exists() else []
    if not matches:
        raise FileNotFoundError(f"nothing in trash named: {rel_path}")
    src = matches[-1]
    p.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(p))
    return f"restored {rel_path}"
