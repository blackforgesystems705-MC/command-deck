from __future__ import annotations

from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout

from deck.models import Project
from deck.theme import PALETTE

EMPTY_TEXT = "Nothing pinned — open a card and hit ‘Set as RIGHT NOW’."


class RightNowBar(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("focusBar")
        self.setStyleSheet(
            f"#focusBar {{"
            f" border:1px solid {PALETTE['cyan']}; border-radius:10px;"
            f" background-color:{PALETTE['panel']}; padding:6px; }}"
        )
        lay = QVBoxLayout(self)
        lab = QLabel("▶ RIGHT NOW")
        lab.setStyleSheet(f"color:{PALETTE['cyan']}; font-size:10px; letter-spacing:3px;")
        self._task = QLabel(EMPTY_TEXT)
        self._task.setStyleSheet(f"color:{PALETTE['text']}; font-size:18px; font-weight:700;")
        self._task.setWordWrap(True)
        lay.addWidget(lab)
        lay.addWidget(self._task)

    def set_project(self, project: Project | None) -> None:
        if project is None:
            self._task.setText(EMPTY_TEXT)
            return
        step = project.next_step.strip() or "(no next step set)"
        self._task.setText(f"{project.name} — {step}")

    def task_text(self) -> str:
        return self._task.text()
