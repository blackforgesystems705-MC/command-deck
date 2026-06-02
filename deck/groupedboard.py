from __future__ import annotations

from datetime import datetime
from typing import Callable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout, QWidget,
)

from deck.board import ProjectCard
from deck.models import Project, compute_led
from deck.theme import PALETTE


class _GroupColumn(QFrame):
    def __init__(self, key: str, label: str, accent: str):
        super().__init__()
        self.key = key
        self._label = label
        self.setStyleSheet(
            f"QFrame {{ background-color:{PALETTE['panel']};"
            f" border:1px solid {PALETTE['border']}; border-radius:10px; }}"
        )
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(10, 10, 10, 10)

        self._header = QLabel(label)
        self._header.setStyleSheet(
            f"color:{accent}; font-weight:700; font-size:13px; letter-spacing:1px;"
        )
        self._lay.addWidget(self._header)

        self.notes = QPlainTextEdit()
        self.notes.setFixedHeight(60)
        self.notes.setPlaceholderText("notes…")
        self.notes.setStyleSheet(
            f"QPlainTextEdit {{ color:{PALETTE['text']}; background:{PALETTE['bg']};"
            f" border:1px dashed {accent}; border-radius:6px; font-size:12px; }}"
        )
        self._lay.addWidget(self.notes)
        self._lay.addStretch()
        self._cards: list[ProjectCard] = []

    def set_count(self, count: int) -> None:
        self._header.setText(f"{self._label}  ·  {count}")

    def add_card(self, card: ProjectCard) -> None:
        self._lay.insertWidget(self._lay.count() - 1, card)
        self._cards.append(card)

    def count(self) -> int:
        return len(self._cards)


class GroupedBoard(QWidget):
    """Columns-of-cards grouped by an arbitrary key. Fed callables so it can
    group projects by AI tag, machine, or anything else."""

    card_clicked = pyqtSignal(str)
    note_changed = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._columns: dict[str, _GroupColumn] = {}

    def populate(self, *, groups: list[str],
                 members: Callable[[str], list[Project]],
                 meta: Callable[[str], tuple[str, str]],
                 get_note: Callable[[str], str],
                 stale_days: int, now: datetime | None = None) -> None:
        now = now or datetime.now()
        for col in self._columns.values():
            col.setParent(None)
            col.deleteLater()
        self._columns = {}
        while self._lay.count():
            self._lay.takeAt(0)

        for key in groups:
            label, accent = meta(key)
            col = _GroupColumn(key, label, accent)
            col.notes.blockSignals(True)
            col.notes.setPlainText(get_note(key))
            col.notes.blockSignals(False)
            col.notes.textChanged.connect(
                lambda k=key: self.note_changed.emit(
                    k, self._columns[k].notes.toPlainText()))
            projects = members(key)
            col.set_count(len(projects))
            for project in projects:
                led = compute_led(project, now, stale_days)
                card = ProjectCard(project, led)
                card.clicked.connect(self.card_clicked)
                col.add_card(card)
            self._columns[key] = col
            self._lay.addWidget(col)

    def card_count(self, key: str) -> int:
        return self._columns[key].count()

    def set_note_text(self, key: str, text: str) -> None:
        self._columns[key].notes.setPlainText(text)

    def click_first_card(self, key: str) -> None:
        card = self._columns[key]._cards[0]
        card.clicked.emit(card.project_name)
