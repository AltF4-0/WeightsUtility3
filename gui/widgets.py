import os
from typing import TypeVar

from PyQt6.QtCore import QMimeData, Qt
from PyQt6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QLabel,
    QLayout,
    QPlainTextEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

L = TypeVar("L", bound=QLayout)


def make_layout(
    cls: type[L],
    parent: QWidget | None = None,
    margins: tuple[int, int, int, int] = (0, 0, 0, 0),
    spacing: int = 0,
) -> L:
    layout = cls(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def repolish(widget: QWidget) -> None:
    """Re-apply the stylesheet after a property change."""
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


def heading(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("title")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def toggle(text: str) -> QCheckBox:
    """A checkbox that theme.py draws as an on/off switch."""
    box = QCheckBox(text)
    box.setCursor(Qt.CursorShape.PointingHandCursor)
    return box


def card() -> tuple[QFrame, QVBoxLayout]:
    """The rounded content panel every page is built from."""
    frame = QFrame()
    frame.setObjectName("card")
    return frame, make_layout(QVBoxLayout, frame, (12, 12, 12, 12), 8)


class Terminal(QPlainTextEdit):
    """Read-only log box that is also a file object, so print() can be redirected into it."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("terminal")
        self.setReadOnly(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._pending = ""

    def write(self, text: str) -> int:
        *lines, self._pending = (self._pending + text).split("\n")
        for line in lines:
            self.appendPlainText(line)
            QApplication.processEvents()
        return len(text)

    def flush(self) -> None:
        if self._pending:
            self.appendPlainText(self._pending)
            self._pending = ""
            QApplication.processEvents()


class DropBox(QFrame):
    """Takes one dropped file whose name ends in one of the given extensions."""

    def __init__(self, placeholder: str, extensions: tuple[str, ...]) -> None:
        super().__init__()
        self.extensions = extensions
        self.placeholder = placeholder
        self.path: str | None = None

        self.setObjectName("dropBox")
        self.setAcceptDrops(True)
        self.setFixedHeight(60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self.label = QLabel(placeholder)
        self.label.setObjectName("dropBoxPath")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        make_layout(QVBoxLayout, self, (8, 8, 8, 8)).addWidget(self.label)

    def _valid_path(self, mime: QMimeData | None) -> str | None:
        urls = mime.urls() if mime is not None else []
        if len(urls) != 1:
            return None
        path = urls[0].toLocalFile()
        ok = os.path.isfile(path) and path.lower().endswith(self.extensions)
        return path if ok else None

    def _set_active(self, active: bool) -> None:
        self.setProperty("active", active)
        repolish(self)

    def dragEnterEvent(self, a0: QDragEnterEvent | None) -> None:
        if a0 is None:
            return
        if self._valid_path(a0.mimeData()):
            self._set_active(True)
            a0.acceptProposedAction()
        else:
            a0.ignore()

    def dragLeaveEvent(self, a0: QDragLeaveEvent | None) -> None:
        self._set_active(False)

    def dropEvent(self, a0: QDropEvent | None) -> None:
        self._set_active(False)
        if a0 is None:
            return
        path = self._valid_path(a0.mimeData())
        if path is None:
            a0.ignore()
            return
        self.path = path
        metrics = self.label.fontMetrics()
        width = max(self.width() - 20, 40)
        elided = metrics.elidedText(os.path.basename(path), Qt.TextElideMode.ElideMiddle, width)
        self.label.setText(elided)
        a0.acceptProposedAction()

    def clear(self) -> None:
        self.path = None
        self.label.setText(self.placeholder)
