from __future__ import annotations

import sys
from pathlib import Path

import math

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import (
    QAction, QBrush, QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QButtonGroup, QHBoxLayout, QLabel, QMainWindow, QMenu, QPushButton,
    QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget,
)

from deck.board import TriageBoard
from deck.config import Config, load_config
from deck.drawer import DetailDrawer
from deck.focus import RightNowBar
from deck.groupedboard import GroupedBoard
from deck.models import Store
from deck.scanner import scan_into_store
from deck.theme import PALETTE, STYLESHEET, ai_meta, machine_meta


def _make_pixmap(size: int = 64) -> QPixmap:
    """Command Deck mark: glowing cyan hexagon on a dark rounded panel.

    Same family/style as the system-monitor tray icon (dark rounded bg + neon
    glyph), but its own distinct hexagon so the two apps don't look identical.
    """
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    cyan = QColor(PALETTE["cyan"])
    # dark rounded panel
    radius = size // 6
    p.setBrush(QBrush(QColor(PALETTE["bg2"])))
    p.setPen(QPen(cyan, max(2, size // 24)))
    p.drawRoundedRect(2, 2, size - 4, size - 4, radius, radius)

    # hexagon (pointy-top), centered
    cx = cy = size / 2
    rad = size * 0.30
    hexagon = QPolygonF(
        [QPointF(cx + rad * math.sin(math.pi / 3 * i),
                 cy - rad * math.cos(math.pi / 3 * i)) for i in range(6)]
    )

    # outer glow
    glow = QRadialGradient(cx, cy, rad * 1.6)
    glow.setColorAt(0.0, QColor(0, 240, 255, 150))
    glow.setColorAt(1.0, QColor(0, 240, 255, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(glow))
    p.drawEllipse(QPointF(cx, cy), rad * 1.6, rad * 1.6)

    # filled hexagon core
    core = QColor(cyan)
    core.setAlpha(70)
    p.setBrush(QBrush(core))
    p.setPen(QPen(cyan, max(2, size // 20)))
    p.drawPolygon(hexagon)
    p.end()
    return pix


def _make_icon(size: int = 64) -> QIcon:
    return QIcon(_make_pixmap(size))


class MainWindow(QMainWindow):
    def __init__(self, config: Config, store_path: Path | None = None):
        super().__init__()
        self.config = config
        self.store_path = store_path or (Path.home() / ".config" / "command-deck" / "projects.json")
        self.store = Store(self.store_path)
        self.store.load()

        self.setWindowTitle("Command Deck")
        self.setWindowIcon(_make_icon())
        self.resize(1180, 640)
        self.setStyleSheet(STYLESHEET)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        # nav row
        nav = QHBoxLayout()
        logo = QLabel("⬢ COMMAND DECK")
        logo.setStyleSheet(f"color:{PALETTE['cyan']}; font-size:18px; font-weight:800; letter-spacing:1.5px;")
        self.board_btn = QPushButton("▦ Board")
        self.ai_btn = QPushButton("✦ AI")
        self.fleet_btn = QPushButton("🖥 Fleet")
        view_group = QButtonGroup(self)
        view_group.setExclusive(True)
        for b, name in ((self.board_btn, "board"), (self.ai_btn, "ai"),
                        (self.fleet_btn, "fleet")):
            b.setCheckable(True)
            view_group.addButton(b)
            b.clicked.connect(lambda _c, n=name: self._show_view(n))
        self.board_btn.setChecked(True)
        refresh_btn = QPushButton("↻ Refresh")
        refresh_btn.clicked.connect(self.refresh)
        vault_btn = QPushButton("🔒 Vault")
        vault_btn.setEnabled(False)  # Phase 3 — locked/inert
        nav.addWidget(logo)
        nav.addStretch()
        for b in (self.board_btn, self.ai_btn, self.fleet_btn, refresh_btn, vault_btn):
            nav.addWidget(b)
        root.addLayout(nav)

        # focus bar
        self.focus = RightNowBar()
        root.addWidget(self.focus)

        # board / ai / fleet views (stacked) + shared drawer
        body = QHBoxLayout()
        self.board = TriageBoard()
        self.ai_view = GroupedBoard()
        self.fleet_view = GroupedBoard()
        self.stack = QStackedWidget()
        self.stack.addWidget(self.board)        # index 0
        self.stack.addWidget(self.ai_view)      # index 1
        self.stack.addWidget(self.fleet_view)   # index 2
        self.drawer = DetailDrawer()
        body.addWidget(self.stack, stretch=1)
        body.addWidget(self.drawer)
        root.addLayout(body)

        self.board.card_clicked.connect(self._on_card_clicked)
        self.board.move_requested.connect(self._on_move)
        self.ai_view.card_clicked.connect(self._on_card_clicked)
        self.ai_view.note_changed.connect(self._on_ai_note)
        self.fleet_view.card_clicked.connect(self._on_card_clicked)
        self.fleet_view.note_changed.connect(self._on_machine_note)
        self.drawer.set_right_now.connect(self._on_set_right_now)
        self.drawer.ai_tag_toggled.connect(self._on_ai_tag)
        self.drawer.machine_changed.connect(self._on_machine_change)

        self._build_tray()
        self.refresh()

    def _build_tray(self):
        self.tray = QSystemTrayIcon(_make_icon(), self)
        menu = QMenu()
        show = QAction("Show / Hide", self)
        show.triggered.connect(self._toggle_visible)
        refresh = QAction("Refresh", self)
        refresh.triggered.connect(self.refresh)
        quit_act = QAction("Quit", self)
        quit_act.triggered.connect(lambda: sys.exit(0))
        menu.addAction(show)
        menu.addAction(refresh)
        menu.addSeparator()
        menu.addAction(quit_act)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("Command Deck")
        self.tray.show()

    def _toggle_visible(self):
        self.hide() if self.isVisible() else self.showNormal()

    def refresh(self):
        scan_into_store(self.store, self.config.scan_roots, self.config.machine_name)
        # the local machine always deserves a Fleet column, whatever it's named
        if self.config.machine_name not in self.store.machines:
            self.store.add_machine(self.config.machine_name)
        self.store.save()
        self.board.populate(self.store, self.config.stale_days)
        self._populate_ai()
        self._populate_fleet()
        self.drawer.set_collaborators(self.store.ai_collaborators)
        self.drawer.set_machines(self.store.machines)
        self._refresh_focus()

    def _populate_ai(self) -> None:
        self.ai_view.populate(
            groups=self.store.ai_collaborators,
            members=self.store.projects_for_ai,
            meta=ai_meta, get_note=self.store.get_ai_note,
            stale_days=self.config.stale_days)

    def _populate_fleet(self) -> None:
        self.fleet_view.populate(
            groups=self.store.machines,
            members=self.store.projects_for_machine,
            meta=machine_meta, get_note=self.store.get_machine_note,
            stale_days=self.config.stale_days)

    def _show_view(self, which: str) -> None:
        self.stack.setCurrentIndex({"board": 0, "ai": 1, "fleet": 2}[which])

    def _on_ai_tag(self, name: str, ai: str, checked: bool) -> None:
        if checked:
            self.store.tag_ai(name, ai)
        else:
            self.store.untag_ai(name, ai)
        self.store.save()
        self._populate_ai()

    def _on_machine_change(self, name: str, machine: str) -> None:
        self.store.set_machine(name, machine)
        self.store.save()
        self._populate_fleet()

    def _on_ai_note(self, ai: str, text: str) -> None:
        self.store.set_ai_note(ai, text)
        self.store.save()

    def _on_machine_note(self, machine: str, text: str) -> None:
        self.store.set_machine_note(machine, text)
        self.store.save()

    def _refresh_focus(self):
        pinned = next((p for p in self.store.all() if p.right_now), None)
        self.focus.set_project(pinned)

    def _on_card_clicked(self, name: str):
        self.drawer.set_project(self.store.get(name))

    def _on_move(self, name: str, column: str):
        self.store.set_column(name, column)
        self.store.save()
        self.board.populate(self.store, self.config.stale_days)

    def _on_set_right_now(self, name: str):
        self.store.set_right_now(name)
        self.store.save()
        self._refresh_focus()


def main():
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    app.setApplicationName("Command Deck")
    app.setDesktopFileName("command-deck")
    app.setWindowIcon(_make_icon())
    app.setQuitOnLastWindowClosed(False)  # stays alive in tray
    win = MainWindow(load_config())
    win.show()
    sys.exit(app.exec())
