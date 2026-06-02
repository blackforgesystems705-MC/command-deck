from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

from deck.models import Store


def _git_last_commit(path: Path) -> datetime | None:
    if not (path / ".git").exists():
        return None
    try:
        out = subprocess.run(
            ["git", "-C", str(path), "log", "-1", "--format=%ct"],
            capture_output=True, text=True, timeout=10,
        )
        if out.returncode == 0 and out.stdout.strip():
            return datetime.fromtimestamp(int(out.stdout.strip()))
    except (subprocess.SubprocessError, ValueError):
        return None
    return None


def _last_activity(path: Path) -> datetime:
    git_time = _git_last_commit(path)
    if git_time is not None:
        return git_time
    return datetime.fromtimestamp(path.stat().st_mtime)


def _has_claude_signal(path: Path) -> bool:
    return (path / ".claude").is_dir() or (path / "CLAUDE.md").exists()


def scan_into_store(store: Store, scan_roots: list[str], machine: str) -> None:
    """For each immediate subdirectory of each root, merge a project into the
    store. Git repos use last-commit time; others use folder mtime. Manual
    fields (column/notes/next_step/right_now) are preserved by Store.merge_scanned."""
    for root_str in scan_roots:
        root = Path(root_str)
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            store.merge_scanned(
                name=child.name,
                machine=machine,
                path=str(child),
                last_activity=_last_activity(child),
            )
            if _has_claude_signal(child):
                store.tag_ai(child.name, "claude")
