# Command Deck

A neon project dashboard that remembers what you started — and what you abandoned.

Command Deck scans your project folders and lays them out across three views so you
always know where things stand, what you're building with which AI, and what lives on
which machine. Anything you leave untouched too long glows **red STALE**. It lives in
your taskbar/tray.

## Three views

- **▦ Board** — status columns: `Started · Parked · Done · In The Pipe`
  (*In The Pipe* = future ideas you haven't started yet). A glowing **RIGHT NOW** bar
  pins the one thing you're focused on.
- **✦ AI** — one column per AI collaborator (`Claude · ChatGPT · Gemini · Copilot` by
  default, editable), each with a free-form notes box and the projects you've tagged to
  it. Repos containing a `.claude/` dir or `CLAUDE.md` auto-tag Claude.
- **🖥 Fleet** — one column per machine, each with its projects and a notes box. Assign a
  project's machine from the detail drawer.

Click any card to open the detail drawer: where it lives, last activity, next step,
quick-open Folder/Terminal/Git-log buttons, plus AI-tag and machine selectors.

## Run

```bash
python3 -m venv --system-site-packages .venv   # PyQt6 comes from your system
./.venv/bin/pip install pytest
./.venv/bin/python -m deck
```

Or just `./run.sh`.

## Config

Optional `~/.config/command-deck/config.toml`:

```toml
scan_roots   = ["~/projects"]   # folders to scan for projects
machine_name = "This Machine"   # label for the local box in the Fleet view
stale_days   = 7                # red-flag projects untouched this many days
```

Your live data lives in `~/.config/command-deck/projects.json` (never committed).

## Test

```bash
QT_QPA_PLATFORM=offscreen ./.venv/bin/python -m pytest -q
```

## License

MIT — see [LICENSE](LICENSE).
