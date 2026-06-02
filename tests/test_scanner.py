import os
import subprocess
from datetime import datetime
from pathlib import Path

from deck.models import Store
from deck.scanner import scan_into_store


def _git_repo(path: Path, commit_epoch: int):
    path.mkdir(parents=True)
    env = {
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
        "GIT_AUTHOR_DATE": f"{commit_epoch} +0000",
        "GIT_COMMITTER_DATE": f"{commit_epoch} +0000",
    }
    full = {**os.environ, **env}
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "f.txt").write_text("hi")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=path, env=full, check=True)


def test_scan_picks_up_git_repo(tmp_path):
    root = tmp_path / "code"
    epoch = int(datetime(2026, 1, 1).timestamp())
    _git_repo(root / "myrepo", epoch)

    store = Store(None)
    scan_into_store(store, [str(root)], machine="This Machine")

    p = store.get("myrepo")
    assert p is not None
    assert p.machine == "This Machine"
    assert p.path == str(root / "myrepo")
    assert p.last_activity.year == 2026


def test_scan_non_git_uses_mtime(tmp_path):
    root = tmp_path / "code"
    plain = root / "notes"
    plain.mkdir(parents=True)

    store = Store(None)
    scan_into_store(store, [str(root)], machine="This Machine")
    assert store.get("notes") is not None


def test_scan_skips_dotdirs_and_missing_roots(tmp_path):
    root = tmp_path / "code"
    (root / ".hidden").mkdir(parents=True)
    store = Store(None)
    # one real root + one that doesn't exist
    scan_into_store(store, [str(root), str(tmp_path / "nope")], machine="X")
    assert store.get(".hidden") is None
    assert store.all() == []


def test_scan_preserves_manual_column(tmp_path):
    root = tmp_path / "code"
    epoch = int(datetime(2026, 1, 1).timestamp())
    _git_repo(root / "myrepo", epoch)

    store = Store(None)
    scan_into_store(store, [str(root)], machine="X")
    store.set_column("myrepo", "parked")
    # rescan — placement must survive
    scan_into_store(store, [str(root)], machine="X")
    assert store.get("myrepo").column == "parked"


def test_autotags_claude_from_signals(tmp_path):
    a = tmp_path / "with_md"; a.mkdir()
    (a / "CLAUDE.md").write_text("# instructions")
    b = tmp_path / "with_dir"; b.mkdir()
    (b / ".claude").mkdir()
    c = tmp_path / "plain"; c.mkdir()

    store = Store(None)
    scan_into_store(store, [str(tmp_path)], "Test")
    assert store.get("with_md").ai_tags == ["claude"]
    assert store.get("with_dir").ai_tags == ["claude"]
    assert store.get("plain").ai_tags == []


def test_rescan_keeps_manual_ai_tag(tmp_path):
    p = tmp_path / "proj"; p.mkdir()
    store = Store(None)
    scan_into_store(store, [str(tmp_path)], "Test")
    store.tag_ai("proj", "gemini")
    scan_into_store(store, [str(tmp_path)], "Test")
    assert store.get("proj").ai_tags == ["gemini"]
