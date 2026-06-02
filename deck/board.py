from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMenu, QVBoxLayout, QWidget

from deck.models import COLUMNS, Store, compute_led
from deck.theme import COLUMN_ACCENT, COLUMN_TITLE, LED_COLORS, PALETTE


class ProjectCard(QFrame):
    clicked = pyqtSignal(str)
    move_requested = pyqtSignal(str, str)

    def __init__(self, project, led: str):
        super().__init__()
        self.project_name = project.name
        accent = COLUMN_ACCENT[project.column]
        self.setStyleSheet(
            f"QFrame {{ background-color:{PALETTE['panel2']};"
            f" border:1px solid {PALETTE['border']};"
            f" border-left:3px solid {accent}; border-radius:8px; }}"
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 9, 10, 9)

        led_color = LED_COLORS.get(led, PALETTE["dim"])
        dot = "●"
        self._name = QLabel(f'<span style="color:{led_color}">{dot}</span> '
                            f'<b>{project.name}</b>')
        self._name.setStyleSheet(f"color:{PALETTE['text']}; font-size:15px;")

        meta_bits = []
        if project.machine:
            meta_bits.append(project.machine)
        if led == "red":
            meta_bits.append('<span style="color:#ff2e4d">STALE</span>')
        meta = QLabel(" · ".join(meta_bits))
        meta.setStyleSheet(f"color:{PALETTE['dim']}; font-size:12px;")

        lay.addWidget(self._name)
        lay.addWidget(meta)

    def name_text(self) -> str:
        return self._name.text()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.project_name)
        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        for col in COLUMNS:
            act = QAction(f"Move to {COLUMN_TITLE[col]}", self)
            act.triggered.connect(
                lambda _checked, c=col: self.move_requested.emit(self.project_name, c)
            )
            menu.addAction(act)
        menu.exec(event.globalPos())


class _Column(QFrame):
    def __init__(self, column: str):
        super().__init__()
        self.column = column
        accent = COLUMN_ACCENT[column]
        self.setStyleSheet(
            f"QFrame {{ background-color:{PALETTE['panel']};"
            f" border:1px solid {PALETTE['border']}; border-radius:10px; }}"
        )
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(10, 10, 10, 10)
        self._header = QLabel(COLUMN_TITLE[column])
        self._header.setStyleSheet(
            f"color:{accent}; font-weight:700; font-size:13px; letter-spacing:1.5px;"
        )
        self._lay.addWidget(self._header)
        self._lay.addStretch()
        self._count = 0

    def clear_cards(self):
        # remove everything except header (index 0) and the trailing stretch
        while self._lay.count() > 2:
            item = self._lay.takeAt(1)
            w = item.widget()
            if w:
                w.deleteLater()
        self._count = 0

    def add_card(self, card: ProjectCard):
        self._lay.insertWidget(self._lay.count() - 1, card)
        self._count += 1

    def count(self) -> int:
        return self._count


class TriageBoard(QWidget):
    card_clicked = pyqtSignal(str)
    move_requested = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self._columns: dict[str, _Column] = {}
        for col in COLUMNS:
            c = _Column(col)
            self._columns[col] = c
            lay.addWidget(c)

    def populate(self, store: Store, stale_days: int, now: datetime | None = None):
        now = now or datetime.now()
        for c in self._columns.values():
            c.clear_cards()
        for project in store.all():
            led = compute_led(project, now, stale_days)
            card = ProjectCard(project, led)
            card.clicked.connect(self.card_clicked)
            card.move_requested.connect(self.move_requested)
            self._columns[project.column].add_card(card)

    def card_count(self, column: str) -> int:
        return self._columns[column].count()
