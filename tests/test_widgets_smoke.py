from datetime import datetime

from deck.focus import RightNowBar
from deck.models import Project


def _proj(name, **kw):
    base = dict(machine="This Machine", path="/tmp", column="started",
                last_activity=datetime.now(), next_step="", notes="",
                links=[], right_now=True)
    base.update(kw)
    return Project(name=name, **base)


def test_rightnow_shows_task(qapp):
    bar = RightNowBar()
    bar.set_project(_proj("poly-weather"))
    assert "poly-weather" in bar.task_text()


def test_rightnow_empty_state(qapp):
    bar = RightNowBar()
    bar.set_project(None)
    assert bar.task_text()  # shows a non-empty placeholder


from deck.board import ProjectCard, TriageBoard
from deck.models import Store


def test_card_exposes_led_and_name(qapp):
    card = ProjectCard(_proj("alpha", column="started"), led="green")
    assert card.project_name == "alpha"
    assert "alpha" in card.name_text()


def test_board_distributes_by_column(qapp):
    store = Store(None)
    store.upsert(_proj("a", column="inpipe"))
    store.upsert(_proj("b", column="started", right_now=False))
    store.upsert(_proj("c", column="parked", right_now=False))
    board = TriageBoard()
    board.populate(store, stale_days=7)
    assert board.card_count("inpipe") == 1
    assert board.card_count("started") == 1
    assert board.card_count("parked") == 1
    assert board.card_count("done") == 0


from deck.drawer import DetailDrawer


def test_drawer_populates_fields(qapp):
    drawer = DetailDrawer()
    p = _proj("poly-weather", path="/tmp/poly", next_step="build backtest",
              notes="moon dev", column="started")
    drawer.set_project(p)
    body = drawer.body_text()
    assert "poly-weather" in body
    assert "/tmp/poly" in body
    assert "build backtest" in body


def test_drawer_set_right_now_signal(qapp):
    drawer = DetailDrawer()
    drawer.set_project(_proj("alpha"))
    captured = []
    drawer.set_right_now.connect(captured.append)
    drawer.trigger_set_right_now()
    assert captured == ["alpha"]


def test_drawer_ai_tag_toggle_emits(qapp):
    drawer = DetailDrawer()
    drawer.set_collaborators(["claude", "gemini"])
    drawer.set_project(_proj("alpha", ai_tags=[]))
    captured = []
    drawer.ai_tag_toggled.connect(
        lambda name, ai, on: captured.append((name, ai, on)))
    drawer._ai_buttons["gemini"].setChecked(True)
    assert captured == [("alpha", "gemini", True)]


def test_drawer_ai_buttons_reflect_existing_tags(qapp):
    drawer = DetailDrawer()
    drawer.set_collaborators(["claude", "gemini"])
    drawer.set_project(_proj("alpha", ai_tags=["claude"]))
    assert drawer._ai_buttons["claude"].isChecked() is True
    assert drawer._ai_buttons["gemini"].isChecked() is False


def test_drawer_machine_select_emits(qapp):
    drawer = DetailDrawer()
    drawer.set_machines(["This Machine", "Server"])
    drawer.set_project(_proj("alpha", machine="This Machine"))
    captured = []
    drawer.machine_changed.connect(lambda n, m: captured.append((n, m)))
    drawer._machine_buttons["Server"].click()
    assert captured == [("alpha", "Server")]


def test_drawer_machine_reflects_current(qapp):
    drawer = DetailDrawer()
    drawer.set_machines(["This Machine", "Server"])
    drawer.set_project(_proj("alpha", machine="Server"))
    assert drawer._machine_buttons["Server"].isChecked() is True
    assert drawer._machine_buttons["This Machine"].isChecked() is False


def test_mainwindow_builds_and_refreshes(qapp, tmp_path):
    from deck.app import MainWindow
    from deck.config import Config

    # one fake git-less project dir
    (tmp_path / "demo").mkdir()
    cfg = Config(scan_roots=[str(tmp_path)], machine_name="Test", stale_days=7)
    win = MainWindow(cfg, store_path=tmp_path / "projects.json")
    win.refresh()
    assert win.board.card_count("started") == 1


def test_mainwindow_has_three_views_and_toggles(qapp, tmp_path):
    from deck.app import MainWindow
    from deck.config import Config

    (tmp_path / "demo").mkdir()
    cfg = Config(scan_roots=[str(tmp_path)], machine_name="Test", stale_days=7)
    win = MainWindow(cfg, store_path=tmp_path / "projects.json")
    win.refresh()
    assert win.stack.indexOf(win.board) == 0
    assert win.stack.indexOf(win.ai_view) == 1
    assert win.stack.indexOf(win.fleet_view) == 2
    win._show_view("ai")
    assert win.stack.currentWidget() is win.ai_view
    win._show_view("fleet")
    assert win.stack.currentWidget() is win.fleet_view
    win._show_view("board")
    assert win.stack.currentWidget() is win.board


def test_mainwindow_tag_and_assign_update_store(qapp, tmp_path):
    from deck.app import MainWindow
    from deck.config import Config

    (tmp_path / "demo").mkdir()
    cfg = Config(scan_roots=[str(tmp_path)], machine_name="Test", stale_days=7)
    win = MainWindow(cfg, store_path=tmp_path / "projects.json")
    win.refresh()
    win._on_ai_tag("demo", "gemini", True)
    assert "gemini" in win.store.get("demo").ai_tags
    win._on_machine_change("demo", "Server")
    assert win.store.get("demo").machine == "Server"
    assert win.store.get("demo").machine_pinned is True
