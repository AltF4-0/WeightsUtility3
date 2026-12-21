from string import Template

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

# Orange accents are fixed; every other colour is derived from the KDE palette.
ACCENTS = {
    "accent": "#FF8000",
    "accent_hover": "#FF9E17",
    "accent_pressed": "#E07000",
    "accent_soft": "#FFBA88",
}

STYLESHEET = Template("""
/* Panels */
QFrame#leftPanel  { background-color: $left; }
QFrame#rightOuter { background-color: $outer; }
QFrame#card       { background-color: $card; border-radius: 6px; }

/* Text */
QLabel#title { font-size: 20pt; font-weight: bold; }
QPlainTextEdit#terminal {
    background-color: $terminal;
    border: 1px solid $terminal_border;
    border-radius: 6px;
    padding: 10px;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
}

/* Buttons */
QPushButton {
    background-color: $accent;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 16px;
}
QPushButton:hover    { background-color: $accent_hover; }
QPushButton:pressed  { background-color: $accent_pressed; }
QPushButton:disabled { background-color: palette(mid); color: rgba(255, 255, 255, 0.5); }
QPushButton#goButton { font-size: 14pt; font-weight: bold; }

/* Toggle switches: the palette when off, soft orange when on */
QCheckBox { spacing: 10px; font-size: 12pt; }
QCheckBox::indicator {
    width: 46px;
    height: 22px;
    border-radius: 14px;
    border: 3px solid $mid;
    background-color: $mid;
}
QCheckBox::indicator:checked { border-color: $accent_soft; background-color: $accent_soft; }

/* Drop boxes, highlighted while a valid file is dragged over them */
QFrame#dropBox {
    border: 2px dashed $mid;
    border-radius: 6px;
    background-color: $drop;
}
QFrame#dropBox[active="true"] {
    border-color: $accent;
    background-color: rgba(255, 128, 0, 0.15);
}
QLabel#dropBoxPath { color: $drop_text; font-size: 10pt; }

/* Side bar */
QWidget#sideBar { background: $sidebar; border-right: 1px solid $border; }
QToolButton#navButton {
    border: none;
    border-radius: 12px;
    background: transparent;
    color: palette(window-text);
    font-weight: bold;
}
QToolButton#navButton:hover   { background: $nav_hover; }
QToolButton#navButton:checked { background: $accent; color: #FFFFFF; }
""")


def _shades(win: QColor) -> dict[str, QColor]:
    if win.lightness() < 128:
        # Dark: panels lift off the window, the outer area and terminal sink below it
        panel = win.lighter(120)
        return {
            "left": panel,
            "card": panel,
            "drop": panel,
            "outer": win.darker(125),
            "terminal": win.darker(115),
            "terminal_border": win.darker(115),
            "sidebar": win.darker(120),
            "border": win.darker(135),
        }
    # Light: the card is the brightest, everything else steps slightly darker
    return {
        "left": win.darker(105),
        "card": win.lighter(105),
        "drop": win.darker(103),
        "outer": win.darker(103),
        "terminal": win.darker(108),
        "terminal_border": win.darker(113),
        "sidebar": win.darker(108),
        "border": win.darker(118),
    }


def window_style() -> str:
    pal = QApplication.palette()
    text = pal.color(QPalette.ColorRole.WindowText)

    def text_alpha(alpha: float) -> str:
        return f"rgba({text.red()}, {text.green()}, {text.blue()}, {alpha})"

    colours = {k: c.name() for k, c in _shades(pal.color(QPalette.ColorRole.Window)).items()}
    return STYLESHEET.substitute(
        ACCENTS,
        **colours,
        mid=pal.color(QPalette.ColorRole.Mid).name(),
        nav_hover=text_alpha(0.10),
        drop_text=text_alpha(0.65),
    )
