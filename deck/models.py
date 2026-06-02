from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path

COLUMNS = ("started", "parked", "done", "inpipe")
ACTIVE_COLUMNS = ("started",)
DEFAULT_AI_COLLABORATORS = ("claude", "chatgpt", "gemini", "copilot")
DEFAULT_MACHINES = ("This Machine", "Server", "Cloud")


@dataclass
class Project:
    name: str
    machine: str
    path: str
    column: str = "started"
    last_activity: datetime = field(default_factory=datetime.now)
    next_step: str = ""
    notes: str = ""
    links: list = field(default_factory=list)
    ai_tags: list = field(default_factory=list)
    right_now: bool = False
    machine_pinned: bool = False


def is_stale(project: Project, now: datetime, stale_days: int) -> bool:
    if project.column not in ACTIVE_COLUMNS:
        return False
    return (now - project.last_activity).days >= stale_days


def compute_led(project: Project, now: datetime, stale_days: int) -> str:
    if is_stale(project, now, stale_days):
        return "red"
    if project.column == "parked":
        return "purple"
    if project.column == "inpipe":
        return "amber"
    # started and done both show a healthy green dot
    return "green"


def _to_dict(p: Project) -> dict:
    d = asdict(p)
    d["last_activity"] = p.last_activity.isoformat()
    return d


def _from_dict(d: dict) -> Project:
    d = dict(d)
    d["last_activity"] = datetime.fromisoformat(d["last_activity"])
    d.setdefault("links", [])
    d.setdefault("ai_tags", [])
    d.setdefault("machine_pinned", False)
    if d.get("column") == "now":          # legacy column removed in Phase 1.5
        d["column"] = "started"
    return Project(**d)


class Store:
    """Holds projects keyed by name. Persists to JSON. Merges scanned facts
    on top of human-edited context without clobbering the latter."""

    def __init__(self, path: Path | None):
        self.path = Path(path) if path is not None else None
        self._projects: dict[str, Project] = {}
        self.ai_notes: dict[str, str] = {}
        self.ai_collaborators: list[str] = list(DEFAULT_AI_COLLABORATORS)
        self.machine_notes: dict[str, str] = {}
        self.machines: list[str] = list(DEFAULT_MACHINES)

    def load(self) -> None:
        self._projects = {}
        self.ai_notes = {}
        self.ai_collaborators = list(DEFAULT_AI_COLLABORATORS)
        self.machine_notes = {}
        self.machines = list(DEFAULT_MACHINES)
        if self.path and self.path.exists():
            raw = json.loads(self.path.read_text())
            for d in raw.get("projects", []):
                p = _from_dict(d)
                self._projects[p.name] = p
            self.ai_notes = dict(raw.get("ai_notes", {}))
            self.machine_notes = dict(raw.get("machine_notes", {}))
            if raw.get("ai_collaborators"):
                self.ai_collaborators = list(raw["ai_collaborators"])
            if raw.get("machines"):
                self.machines = list(raw["machines"])

    def save(self) -> None:
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "projects": [_to_dict(p) for p in self._projects.values()],
            "ai_notes": self.ai_notes,
            "ai_collaborators": self.ai_collaborators,
            "machine_notes": self.machine_notes,
            "machines": self.machines,
        }
        self.path.write_text(json.dumps(payload, indent=2))

    def upsert(self, project: Project) -> None:
        self._projects[project.name] = project

    def get(self, name: str) -> Project | None:
        return self._projects.get(name)

    def all(self) -> list[Project]:
        return list(self._projects.values())

    def by_column(self, column: str) -> list[Project]:
        return [p for p in self._projects.values() if p.column == column]

    def merge_scanned(self, name: str, machine: str, path: str,
                      last_activity: datetime) -> None:
        existing = self._projects.get(name)
        if existing:
            if not existing.machine_pinned:
                existing.machine = machine
            existing.path = path
            existing.last_activity = last_activity
        else:
            self._projects[name] = Project(
                name=name, machine=machine, path=path,
                column="started", last_activity=last_activity,
            )

    def set_right_now(self, name: str) -> None:
        for p in self._projects.values():
            p.right_now = (p.name == name)

    def set_column(self, name: str, column: str) -> None:
        if column not in COLUMNS:
            raise ValueError(f"unknown column: {column}")
        p = self._projects.get(name)
        if p:
            p.column = column

    def tag_ai(self, name: str, ai: str) -> None:
        p = self._projects.get(name)
        if p and ai not in p.ai_tags:
            p.ai_tags.append(ai)

    def untag_ai(self, name: str, ai: str) -> None:
        p = self._projects.get(name)
        if p and ai in p.ai_tags:
            p.ai_tags.remove(ai)

    def projects_for_ai(self, ai: str) -> list[Project]:
        return [p for p in self._projects.values() if ai in p.ai_tags]

    def get_ai_note(self, ai: str) -> str:
        return self.ai_notes.get(ai, "")

    def set_ai_note(self, ai: str, text: str) -> None:
        self.ai_notes[ai] = text

    def add_collaborator(self, ai: str) -> None:
        if ai not in self.ai_collaborators:
            self.ai_collaborators.append(ai)

    def remove_collaborator(self, ai: str) -> None:
        if ai in self.ai_collaborators:
            self.ai_collaborators.remove(ai)

    def set_machine(self, name: str, machine: str) -> None:
        p = self._projects.get(name)
        if p:
            p.machine = machine
            p.machine_pinned = True

    def projects_for_machine(self, machine: str) -> list[Project]:
        return [p for p in self._projects.values() if p.machine == machine]

    def get_machine_note(self, machine: str) -> str:
        return self.machine_notes.get(machine, "")

    def set_machine_note(self, machine: str, text: str) -> None:
        self.machine_notes[machine] = text

    def add_machine(self, machine: str) -> None:
        if machine not in self.machines:
            self.machines.append(machine)

    def remove_machine(self, machine: str) -> None:
        if machine in self.machines:
            self.machines.remove(machine)
