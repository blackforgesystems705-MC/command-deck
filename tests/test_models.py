from datetime import datetime, timedelta

from deck.models import Project, Store, compute_led, is_stale

NOW = datetime(2026, 5, 31, 12, 0, 0)


def _proj(**kw):
    base = dict(
        name="x", machine="This Machine", path="/tmp/x", column="started",
        last_activity=NOW, next_step="", notes="", links=[], right_now=False,
    )
    base.update(kw)
    return Project(**base)


def test_is_stale_only_for_active_columns():
    old = NOW - timedelta(days=30)
    assert is_stale(_proj(column="started", last_activity=old), NOW, 7) is True
    # parked, done and inpipe are never "stale" — only Started is active work
    assert is_stale(_proj(column="parked", last_activity=old), NOW, 7) is False
    assert is_stale(_proj(column="done", last_activity=old), NOW, 7) is False
    assert is_stale(_proj(column="inpipe", last_activity=old), NOW, 7) is False
    assert is_stale(_proj(column="started", last_activity=NOW), NOW, 7) is False


def test_compute_led():
    old = NOW - timedelta(days=30)
    assert compute_led(_proj(column="started", last_activity=old), NOW, 7) == "red"
    assert compute_led(_proj(column="started", last_activity=NOW), NOW, 7) == "green"
    assert compute_led(_proj(column="parked", last_activity=old), NOW, 7) == "purple"
    assert compute_led(_proj(column="inpipe", last_activity=NOW), NOW, 7) == "amber"
    assert compute_led(_proj(column="done", last_activity=old), NOW, 7) == "green"


def test_load_migrates_now_to_started(tmp_path):
    p = tmp_path / "projects.json"
    p.write_text(
        '{"projects": [{"name": "old", "machine": "m", "path": "/p",'
        ' "column": "now", "last_activity": "2026-05-01T00:00:00",'
        ' "next_step": "", "notes": "", "links": [], "right_now": false}]}'
    )
    store = Store(p)
    store.load()
    assert store.get("old").column == "started"


def test_store_roundtrip(tmp_path):
    store = Store(tmp_path / "projects.json")
    store.upsert(_proj(name="alpha", next_step="ship it"))
    store.save()

    reloaded = Store(tmp_path / "projects.json")
    reloaded.load()
    assert reloaded.get("alpha").next_step == "ship it"
    assert reloaded.get("alpha").last_activity == NOW


def test_new_project_fields_default_and_roundtrip(tmp_path):
    store = Store(tmp_path / "projects.json")
    p = _proj(name="alpha")
    assert p.ai_tags == []              # default
    assert p.machine_pinned is False     # default
    p.ai_tags = ["claude", "gemini"]
    p.machine_pinned = True
    store.upsert(p)
    store.save()

    reloaded = Store(tmp_path / "projects.json")
    reloaded.load()
    assert reloaded.get("alpha").ai_tags == ["claude", "gemini"]
    assert reloaded.get("alpha").machine_pinned is True


def test_merge_preserves_manual_fields():
    store = Store(None)
    store.upsert(_proj(name="alpha", column="parked", next_step="resume scraper",
                       notes="hold", right_now=True))
    # a fresh scan reports new path + activity but no human context
    newer = NOW + timedelta(days=1)
    store.merge_scanned(name="alpha", machine="Server", path="/new/path",
                        last_activity=newer)

    p = store.get("alpha")
    assert p.column == "parked"          # manual placement kept
    assert p.next_step == "resume scraper"
    assert p.notes == "hold"
    assert p.right_now is True
    assert p.path == "/new/path"         # scanned facts refreshed
    assert p.machine == "Server"
    assert p.last_activity == newer


def test_default_collaborators_and_notes():
    store = Store(None)
    assert store.ai_collaborators == ["claude", "chatgpt", "gemini", "copilot"]
    assert store.get_ai_note("claude") == ""


def test_tag_untag_and_projects_for_ai():
    store = Store(None)
    store.upsert(_proj(name="a"))
    store.upsert(_proj(name="b"))
    store.tag_ai("a", "claude")
    store.tag_ai("a", "claude")          # idempotent
    store.tag_ai("b", "gemini")
    assert store.get("a").ai_tags == ["claude"]
    assert [p.name for p in store.projects_for_ai("claude")] == ["a"]
    store.untag_ai("a", "claude")
    assert store.projects_for_ai("claude") == []


def test_collaborator_add_remove_and_notes_persist(tmp_path):
    store = Store(tmp_path / "projects.json")
    store.add_collaborator("openclaw")
    store.add_collaborator("openclaw")   # idempotent
    store.remove_collaborator("chatgpt")
    store.set_ai_note("claude", "main driver")
    store.save()

    reloaded = Store(tmp_path / "projects.json")
    reloaded.load()
    assert "openclaw" in reloaded.ai_collaborators
    assert "chatgpt" not in reloaded.ai_collaborators
    assert reloaded.get_ai_note("claude") == "main driver"


def test_default_machines():
    store = Store(None)
    assert store.machines == ["This Machine", "Server", "Cloud"]


def test_set_machine_pins_and_groups():
    store = Store(None)
    store.upsert(_proj(name="a", machine="This Machine"))
    store.set_machine("a", "Server")
    assert store.get("a").machine == "Server"
    assert store.get("a").machine_pinned is True
    assert [p.name for p in store.projects_for_machine("Server")] == ["a"]


def test_merge_scanned_respects_pinned_machine():
    store = Store(None)
    store.upsert(_proj(name="a", machine="This Machine"))
    store.set_machine("a", "Server")                  # pin it
    store.merge_scanned(name="a", machine="This Machine",
                        path="/p", last_activity=NOW)
    assert store.get("a").machine == "Server"          # not clobbered

    store.upsert(_proj(name="b", machine="This Machine"))   # unpinned
    store.merge_scanned(name="b", machine="Cloud",
                        path="/p", last_activity=NOW)
    assert store.get("b").machine == "Cloud"           # unpinned updates


def test_machine_add_remove_and_notes_persist(tmp_path):
    store = Store(tmp_path / "projects.json")
    store.add_machine("Steam Deck")
    store.remove_machine("Cloud")
    store.set_machine_note("Server", "home server")
    store.save()

    reloaded = Store(tmp_path / "projects.json")
    reloaded.load()
    assert "Steam Deck" in reloaded.machines
    assert "Cloud" not in reloaded.machines
    assert reloaded.get_machine_note("Server") == "home server"


def test_merge_adds_new_as_started():
    store = Store(None)
    store.merge_scanned(name="brandnew", machine="This Machine", path="/p",
                        last_activity=NOW)
    assert store.get("brandnew").column == "started"
    assert store.get("brandnew").right_now is False
