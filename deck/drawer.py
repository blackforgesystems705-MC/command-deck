from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout,
)

from deck.models import Project
from deck.theme import PALETTE


class DetailDrawer(QFrame):
    set_right_now = pyqtSignal(str)
    ai_tag_toggled = pyqtSignal(str, str, bool)
    machine_changed = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.setFixedWidth(330)
        self.setStyleSheet(
            f"QFrame#drawer {{ background-color:{PALETTE['panel']};"
            f" border:1px solid {PALETTE['cyan']}; border-radius:10px; }}"
        )
        self.setObjectName("drawer")
        self._project: Project | None = None
        self._collaborators: list[str] = []
        self._ai_buttons: dict[str, QPushButton] = {}
        self._machines: list[str] = []
        self._machine_buttons: dict[str, QPushButton] = {}
        self._machine_group: QButtonGroup | None = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        self._title = QLabel("Select a card")
        self._title.setWordWrap(True)
        self._title.setStyleSheet(f"color:{PALETTE['text']}; font-size:18px; font-weight:700;")
        self._body = QLabel("Click any project to see where it lives, its last\nactivity, and quick-open actions.")
        self._body.setWordWrap(True)
        self._body.setStyleSheet(f"color:{PALETTE['dim']}; font-size:14px; line-height:150%;")
        self._body.setTextFormat(Qt.TextFormat.RichText)
        self._body.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._ai_label = QLabel("Tag AI")
        self._ai_label.setStyleSheet(
            f"color:{PALETTE['dim']}; font-size:11px; letter-spacing:1px;")
        self._ai_grid = QGridLayout()
        self._ai_grid.setContentsMargins(0, 0, 0, 0)
        self._ai_grid.setSpacing(6)

        self._machine_label = QLabel("Machine")
        self._machine_label.setStyleSheet(
            f"color:{PALETTE['dim']}; font-size:11px; letter-spacing:1px;")
        self._machine_grid = QGridLayout()
        self._machine_grid.setContentsMargins(0, 0, 0, 0)
        self._machine_grid.setSpacing(6)

        self._pin = QPushButton("▶ Set as RIGHT NOW")
        self._pin.clicked.connect(self.trigger_set_right_now)

        row = QHBoxLayout()
        self._open_folder = QPushButton("📂 Folder")
        self._open_term = QPushButton("⌥ Terminal")
        self._git_log = QPushButton("≡ Git log")
        self._open_folder.clicked.connect(self._do_open_folder)
        self._open_term.clicked.connect(self._do_open_terminal)
        self._git_log.clicked.connect(self._do_git_log)
        for b in (self._open_folder, self._open_term, self._git_log):
            row.addWidget(b)

        # Content clusters at the top; actions sit just below it (no mid-panel void).
        lay.addWidget(self._title)
        lay.addWidget(self._body)
        lay.addSpacing(4)
        lay.addWidget(self._ai_label)
        lay.addLayout(self._ai_grid)
        lay.addSpacing(2)
        lay.addWidget(self._machine_label)
        lay.addLayout(self._machine_grid)
        lay.addSpacing(4)
        lay.addWidget(self._pin)
        lay.addLayout(row)
        lay.addStretch(1)

    def set_project(self, project: Project | None) -> None:
        self._project = project
        if project is None:
            self._title.setText("Select a card")
            self._body.setText("Click any project to see where it lives, its last "
                               "activity, and quick-open actions.")
            for b in (self._open_folder, self._open_term, self._git_log):
                b.setEnabled(False)
            self._rebuild_ai_buttons()
            self._rebuild_machine_buttons()
            return
        self._title.setText(project.name)
        rows = [
            f"📍 <b>{project.machine}</b> · {project.path}",
            "",
            f"<b>Last activity:</b> {project.last_activity:%Y-%m-%d}",
            f"<b>Next step:</b> {project.next_step or '(none set)'}",
            f"<b>Notes:</b> {project.notes or '(none)'}",
        ]
        self._body.setText("<br>".join(rows))
        exists = Path(project.path).is_dir()
        for b in (self._open_folder, self._open_term, self._git_log):
            b.setEnabled(exists)
        self._rebuild_ai_buttons()
        self._rebuild_machine_buttons()

    def set_collaborators(self, ais: list[str]) -> None:
        self._collaborators = list(ais)
        self._rebuild_ai_buttons()

    def set_machines(self, machines: list[str]) -> None:
        self._machines = list(machines)
        self._rebuild_machine_buttons()

    def _rebuild_ai_buttons(self) -> None:
        for btn in self._ai_buttons.values():
            btn.setParent(None)
            btn.deleteLater()
        self._ai_buttons = {}
        tags = self._project.ai_tags if self._project else []
        for i, ai in enumerate(self._collaborators):
            btn = QPushButton(ai.title())
            btn.setCheckable(True)
            btn.blockSignals(True)
            btn.setChecked(ai in tags)
            btn.blockSignals(False)
            btn.toggled.connect(lambda on, a=ai: self._emit_ai_toggle(a, on))
            self._ai_grid.addWidget(btn, i // 2, i % 2)
            self._ai_buttons[ai] = btn

    def _emit_ai_toggle(self, ai: str, on: bool) -> None:
        if self._project:
            self.ai_tag_toggled.emit(self._project.name, ai, on)

    def _rebuild_machine_buttons(self) -> None:
        for btn in self._machine_buttons.values():
            btn.setParent(None)
            btn.deleteLater()
        self._machine_buttons = {}
        self._machine_group = QButtonGroup(self)
        self._machine_group.setExclusive(True)
        current = self._project.machine if self._project else None
        for i, machine in enumerate(self._machines):
            btn = QPushButton(machine)
            btn.setCheckable(True)
            btn.blockSignals(True)
            btn.setChecked(machine == current)
            btn.blockSignals(False)
            btn.clicked.connect(lambda _checked, m=machine: self._emit_machine(m))
            self._machine_group.addButton(btn)
            self._machine_grid.addWidget(btn, i // 2, i % 2)
            self._machine_buttons[machine] = btn

    def _emit_machine(self, machine: str) -> None:
        if self._project:
            self.machine_changed.emit(self._project.name, machine)

    def body_text(self) -> str:
        return f"{self._title.text()} {self._body.text()}"

    def trigger_set_right_now(self) -> None:
        if self._project:
            self.set_right_now.emit(self._project.name)

    def _do_open_folder(self) -> None:
        if self._project:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._project.path))

    def _do_open_terminal(self) -> None:
        if not self._project:
            return
        for term in ("gnome-terminal", "kgx", "konsole", "xterm"):
            if shutil.which(term):
                subprocess.Popen([term], cwd=self._project.path)
                return

    def _do_git_log(self) -> None:
        if not self._project:
            return
        term = next((t for t in ("gnome-terminal", "kgx", "konsole", "xterm")
                     if shutil.which(t)), None)
        if term:
            subprocess.Popen(
                [term, "--", "bash", "-c", "git log --oneline -20; exec bash"],
                cwd=self._project.path,
            )
