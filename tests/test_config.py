from pathlib import Path
from deck.config import Config, load_config


def test_defaults_when_no_file(tmp_path):
    cfg = load_config(tmp_path / "missing.toml")
    assert cfg.stale_days == 7
    assert cfg.machine_name  # non-empty string
    assert len(cfg.scan_roots) >= 1
    # scan roots are expanded to absolute paths
    assert all(Path(r).is_absolute() for r in cfg.scan_roots)


def test_reads_values_from_toml(tmp_path):
    f = tmp_path / "config.toml"
    f.write_text(
        'scan_roots = ["~/Projects", "/srv/code"]\n'
        'machine_name = "Server"\n'
        'stale_days = 14\n'
    )
    cfg = load_config(f)
    assert cfg.machine_name == "Server"
    assert cfg.stale_days == 14
    assert cfg.scan_roots[1] == "/srv/code"
    assert cfg.scan_roots[0] == str(Path("~/Projects").expanduser())
