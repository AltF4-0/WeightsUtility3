import os
from contextlib import redirect_stdout
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from excel import modify_xls
from pdf import modify_pdf
from widgets import DropBox, Terminal, card, heading, make_layout, toggle

INPUT_DIR = Path.home() / "Downloads"
OUTPUT_DIR = Path.home() / "Desktop"


# Page 1: Weights Utility
class Page1(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.terminal = Terminal()
        self.excel_drop = DropBox(".xls", (".xls", ".xlsx"))
        self.pdf_drop = DropBox(".pdf", (".pdf",))

        self.go_button = QPushButton("Go")
        self.go_button.setObjectName("goButton")
        self.go_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.go_button.setFixedHeight(42)
        self.go_button.clicked.connect(self._execute)

        # One entry per job the Go button can run: (toggle, drop box, modifier, name)
        self.jobs = [
            (toggle("Weight Sheet"), self.excel_drop, modify_xls, "Spreadsheet"),
            (toggle("Stickers"), self.pdf_drop, modify_pdf, "Stickers"),
        ]

        root = make_layout(QHBoxLayout, self)
        root.addWidget(self._left_panel(), 1)
        root.addWidget(self._right_panel(), 6)

    def _left_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("leftPanel")
        layout = make_layout(QVBoxLayout, panel, (12, 16, 12, 16))

        layout.addWidget(heading("Weights Utility"))
        layout.addSpacing(16)
        for switch, *_ in self.jobs:
            layout.addWidget(switch)
            layout.addSpacing(12)
        layout.addStretch()
        layout.addWidget(self.go_button)
        return panel

    def _right_panel(self) -> QFrame:
        outer = QFrame()
        outer.setObjectName("rightOuter")
        content, layout = card()
        make_layout(QVBoxLayout, outer, (24, 24, 24, 24)).addWidget(content)

        drops = make_layout(QHBoxLayout, spacing=8)
        drops.addWidget(self.excel_drop)
        drops.addWidget(self.pdf_drop)

        layout.addWidget(self.terminal, 1)
        layout.addLayout(drops)
        return outer

    def _execute(self) -> None:
        self.terminal.clear()
        self.go_button.setEnabled(False)
        try:
            with redirect_stdout(self.terminal):  # modifier print()s land in the terminal
                print(f"Working dir: {os.getcwd()}")
                for switch, drop, modify, name in self.jobs:
                    if not switch.isChecked():
                        continue
                    source = Path(drop.path) if drop.path else None
                    print(f"Entering {modify.__name__}… ({source or INPUT_DIR} -> {OUTPUT_DIR})")
                    modify(INPUT_DIR, OUTPUT_DIR, input_file=source)
                    print(f"{name} done.")
        except Exception as e:  # noqa: BLE001
            print(f"ERROR: {type(e).__name__}: {e}", file=self.terminal)
        finally:
            self.terminal.flush()
            self.excel_drop.clear()
            self.pdf_drop.clear()
            self.go_button.setEnabled(True)
