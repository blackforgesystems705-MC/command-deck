from __future__ import annotations

import socket
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "command-deck" / "config.toml"


@dataclass
class Config:
    scan_roots: list[str] = field(default_factory=list)
    machine_name: str = "this-machine"
    stale_days: int = 7


def _default_machine_name() -> str:
    try:
        return socket.gethostname() or "this-machine"
    except Exception:
        return "this-machine"


def _expand(p: str) -> str:
    return str(Path(p).expanduser())


def load_config(path: Path | None = None) -> Config:
    path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    data: dict = {}
    if path.exists():
        with open(path, "rb") as f:
            data = tomllib.load(f)

    roots = data.get("scan_roots") or [str(Path.home() / "projects")]
    return Config(
        scan_roots=[_expand(r) for r in roots],
        machine_name=data.get("machine_name") or _default_machine_name(),
        stale_days=int(data.get("stale_days", 7)),
    )
