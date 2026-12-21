from PyQt6.QtWidgets import QVBoxLayout, QWidget

from gui.widgets import card, heading, make_layout


# Page 2: blank page to build on
class Page2(QWidget):
    def __init__(self) -> None:
        super().__init__()
        panel, layout = card()
        layout.addWidget(heading("Page 2"), 1)
        make_layout(QVBoxLayout, self, (24, 24, 24, 24)).addWidget(panel)
