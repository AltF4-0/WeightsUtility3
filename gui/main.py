#!/usr/bin/env python3
import os
import sys
from pathlib import Path

from PyQt6.QtCore import QEvent, QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui.pages.page_1 import Page1
from gui.pages.page_2 import Page2
from gui.theme import window_style
from gui.widgets import make_layout

# Side bar button & icon sizes
BUTTON_SIZE = 56
ICON_SIZE = 28

# Pages shown in the sidebar: name -> (page class, freedesktop icon names to try, in order)
PAGES = {
    "Weights Utility": (Page1, ["x-office-spreadsheet", "table", "view-grid", "document-new"]),
    "Page 2": (Page2, ["x-office-presentation"]),
}


def resource_path(relative: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, relative)


def nav_button(name: str, icon_names: list[str]) -> QToolButton:
    btn = QToolButton()
    btn.setObjectName("navButton")
    btn.setFixedSize(BUTTON_SIZE, BUTTON_SIZE)
    btn.setCheckable(True)
    btn.setToolTip(name)

    # First icon found in the current icon theme
    icon = next((QIcon.fromTheme(n) for n in icon_names if QIcon.hasThemeIcon(n)), QIcon())
    if icon.isNull():
        # No icon in the theme: fall back to the first letter of the page name
        btn.setText(name[0])
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    else:
        btn.setIcon(icon)
        btn.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
    return btn


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("WeightsUtility3")
        self.setMinimumSize(420, 256)
        self.resize(600, 420)

        stack = QStackedWidget()

        bar = QWidget()
        bar.setObjectName("sideBar")
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bar.setFixedWidth(BUTTON_SIZE + 16)
        bar_layout = make_layout(QVBoxLayout, bar, (8, 8, 8, 8), 8)

        group = QButtonGroup(bar)  # exclusive by default
        for i, (name, (page_class, icon_names)) in enumerate(PAGES.items()):
            btn = nav_button(name, icon_names)
            btn.setChecked(i == 0)
            group.addButton(btn, i)
            bar_layout.addWidget(btn)
            stack.addWidget(page_class())
        bar_layout.addStretch(1)
        group.idClicked.connect(stack.setCurrentIndex)

        central = QWidget()
        root = make_layout(QHBoxLayout, central)
        root.addWidget(bar)
        root.addWidget(stack, 1)
        self.setCentralWidget(central)

        self.restyle()

    # Theme handling: re-derive the shades whenever KDE's palette changes
    def restyle(self) -> None:
        css = window_style()
        # setStyleSheet itself fires a palette change, so skip no-op updates to avoid a loop
        if css != self.styleSheet():
            self.setStyleSheet(css)

    def changeEvent(self, a0: QEvent | None) -> None:
        palette_events = (QEvent.Type.PaletteChange, QEvent.Type.ApplicationPaletteChange)
        if a0 is not None and a0.type() in palette_events:
            self.restyle()
        super().changeEvent(a0)


def main() -> None:
    os.chdir(Path.home())

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setDesktopFileName("WeightsUtility3")
    app.setWindowIcon(QIcon(resource_path("weightsutility3.png")))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
