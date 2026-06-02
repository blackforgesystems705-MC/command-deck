from datetime import datetime

from deck.groupedboard import GroupedBoard
from deck.models import Project
from deck.theme import ai_meta


def _proj(name, ai_tags):
    return Project(name=name, machine="m", path="/tmp", column="started",
                   last_activity=datetime.now(), ai_tags=ai_tags)


def _members_factory(projects):
    def members(key):
        return [p for p in projects if key in p.ai_tags]
    return members


def test_groups_members_by_key(qapp):
    projects = [_proj("a", ["claude"]), _proj("b", ["claude", "gemini"]),
                _proj("c", [])]
    board = GroupedBoard()
    board.populate(groups=["claude", "gemini"], members=_members_factory(projects),
                   meta=ai_meta, get_note=lambda k: "", stale_days=7)
    assert board.card_count("claude") == 2
    assert board.card_count("gemini") == 1


def test_note_edit_emits(qapp):
    board = GroupedBoard()
    board.populate(groups=["claude"], members=lambda k: [],
                   meta=ai_meta, get_note=lambda k: "", stale_days=7)
    captured = []
    board.note_changed.connect(lambda k, txt: captured.append((k, txt)))
    board.set_note_text("claude", "main driver")
    assert captured == [("claude", "main driver")]


def test_card_click_emits(qapp):
    projects = [_proj("a", ["claude"])]
    board = GroupedBoard()
    board.populate(groups=["claude"], members=_members_factory(projects),
                   meta=ai_meta, get_note=lambda k: "", stale_days=7)
    captured = []
    board.card_clicked.connect(captured.append)
    board.click_first_card("claude")
    assert captured == ["a"]
