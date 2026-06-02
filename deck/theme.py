"""Neon palette + Qt stylesheet, matching the approved Command Deck mockup."""

PALETTE = {
    "bg":     "#04060c",
    "bg2":    "#070b14",
    "panel":  "#0c1320",
    "panel2": "#101a2c",
    "border": "#16414f",
    "cyan":   "#00f0ff",
    "blue":   "#2f7bff",
    "green":  "#1dff9b",
    "purple": "#c14dff",
    "amber":  "#ffb33d",
    "red":    "#ff2e4d",
    "text":   "#dff6ff",
    "dim":    "#6a8a9c",
}

# LED name -> color (matches models.compute_led return values)
LED_COLORS = {
    "cyan":   PALETTE["cyan"],
    "green":  PALETTE["green"],
    "purple": PALETTE["purple"],
    "amber":  PALETTE["amber"],
    "red":    PALETTE["red"],
}

# Per-column accent used for headers and card left-borders.
COLUMN_ACCENT = {
    "started": PALETTE["green"],
    "parked":  PALETTE["purple"],
    "done":    PALETTE["blue"],
    "inpipe":  PALETTE["amber"],
}

COLUMN_TITLE = {
    "started": "▸ Started", "parked": "⏸ Parked",
    "done": "✓ Done", "inpipe": "✦ In The Pipe",
}

STYLESHEET = f"""
QMainWindow, QWidget {{
    background-color: {PALETTE['bg']};
    color: {PALETTE['text']};
    font-family: "Inter", "Segoe UI", sans-serif;
    font-size: 14px;
}}
QLabel {{ background: transparent; border: none; }}
QPushButton {{
    background-color: {PALETTE['panel']};
    border: 1px solid {PALETTE['border']};
    border-radius: 6px;
    color: {PALETTE['text']};
    font-size: 13px;
    padding: 8px 14px;
}}
QPushButton:hover {{ border: 1px solid {PALETTE['cyan']}; }}
QScrollArea {{ border: none; }}
QMenu {{
    background-color: {PALETTE['panel']};
    color: {PALETTE['text']};
    border: 1px solid {PALETTE['border']};
}}
QMenu::item:selected {{ background-color: {PALETTE['panel2']}; color: {PALETTE['cyan']}; }}
"""


# Grouped-view display: key -> (label, accent). Unknown/user-added keys fall
# back to a generic glyph so the board still renders.
AI_META = {
    "claude":  ("🔮 Claude",  PALETTE["purple"]),
    "chatgpt": ("✶ ChatGPT",  PALETTE["green"]),
    "gemini":  ("✦ Gemini",   PALETTE["blue"]),
    "copilot": ("⚙ Copilot",  PALETTE["cyan"]),
}

MACHINE_META = {
    "This Machine": ("🖥 This Machine", PALETTE["cyan"]),
    "Server":       ("🗄 Server",       PALETTE["green"]),
    "Cloud":        ("☁ Cloud",         PALETTE["blue"]),
}


def ai_meta(ai: str) -> tuple[str, str]:
    return AI_META.get(ai, (f"◆ {ai.title()}", PALETTE["cyan"]))


def machine_meta(machine: str) -> tuple[str, str]:
    return MACHINE_META.get(machine, (f"🖥 {machine}", PALETTE["cyan"]))
