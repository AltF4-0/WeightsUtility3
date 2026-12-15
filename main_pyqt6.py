#!/usr/bin/env python3
import csv
import datetime
import os
import sys
from pathlib import Path

from openpyxl import Workbook
from PyQt6.QtCore import (
    QMimeData,
    QRectF,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QFont,
    QIcon,
    QIntValidator,
    QMouseEvent,
    QPainter,
    QPaintEvent,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from excel_modifier import modify_excel
from hsheet import generate_hsheet
from pdf_modifier import modify_pdf
from theme import (
DARK_STYLESHEET,
LIGHT_STYLESHEET,
)

# Resource paths
BASE_DIR = os.path.expanduser("~")
os.chdir(BASE_DIR)

def resource_path(relative):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)

# Database
DATABASE_DIR = Path.home() / "HDB"
FIELDS = ["Time", "ID", "Variety", "OrderQTY", "PalletQTY", "RollType", "PalletType"]
VARIETIES = ["Kikuyu", "Sir Walter"]
PALLET_TYPES = ["H", "Chep", "Loscam"]

def today_path(now: datetime.datetime) -> Path:
    return DATABASE_DIR / f"HSheet_{now.strftime('%Y_%m_%d')}.csv"

def derive_fields(Variety, OrderQTY, PalletType):
    """Work out ID, PalletQTY and RollType from the three entered fields."""
    ID = ""          # TODO: rule for ID
    PalletQTY = ""   # TODO: rule for PalletQTY
    RollType = ""    # TODO: rule for RollType
    return ID, PalletQTY, RollType

def save_row(Variety, OrderQTY, PalletType):
    ID, PalletQTY, RollType = derive_fields(Variety, OrderQTY, PalletType)
    DATABASE_DIR.mkdir(exist_ok=True)
    db_now = datetime.datetime.now(datetime.timezone.utc).astimezone()
    path = today_path(db_now)
    new_file = not path.exists()
    with open(path, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(FIELDS)
        writer.writerow([db_now.strftime("%H:%M:%S"), ID, Variety, OrderQTY, PalletQTY, RollType, PalletType])

def read_today() -> list[list[str]]:
    """All of today's rows, without the Time column."""
    db_now = datetime.datetime.now(datetime.timezone.utc).astimezone()
    path = today_path(db_now)
    if not path.exists():
        return []
    with open(path, newline="") as f:
        reader = csv.reader(f)
        next(reader, None)  # skip header
        return [(row + [""] * len(FIELDS))[1:len(FIELDS)] for row in reader if row]

# Toggle Widgets
class ToggleSwitch(QWidget):
    def __init__(self, label: str, parent=None):
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._track = QPushButton()
        self._track.setFixedSize(52, 28)
        self._track.setCheckable(True)
        self._track.setCursor(Qt.CursorShape.PointingHandCursor)
        self._track.setObjectName("toggleOff")
        self._track.toggled.connect(self._on_toggle)

        self._label = QLabel(label)
        self._label.setFont(QFont("Segoe UI", 12))

        layout.addWidget(self._track)
        layout.addWidget(self._label)

    def _on_toggle(self, checked: bool):
        self._track.setObjectName("toggleOn" if checked else "toggleOff")
        style = self._track.style()
        if style is not None:
            style.unpolish(self._track)
            style.polish(self._track)
        self._track.update()

    def isChecked(self) -> bool:
        return self._track.isChecked()


# Theme toggle
class ThemeToggle(QWidget):
    toggled = pyqtSignal(bool)

    def __init__(self, parent=None, dark_mode: bool = False):
        super().__init__(parent)
        self.setFixedSize(40, 20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._dark_mode = dark_mode
        self._notch_pos = 1.0 if dark_mode else 0.0
        self._notch_target = self._notch_pos

        self._timer = QTimer(self)
        self._timer.setInterval(15)
        self._timer.timeout.connect(self._animate_step)

    def mousePressEvent(self, a0: QMouseEvent | None) -> None:
        if a0 is not None and a0.button() == Qt.MouseButton.LeftButton:
            self._dark_mode = not self._dark_mode
            self._notch_target = 1.0 if self._dark_mode else 0.0
            self._timer.start()
            self.toggled.emit(self._dark_mode)

    def _animate_step(self):
        step = 0.18
        diff = self._notch_target - self._notch_pos
        if abs(diff) < 0.01:
            self._notch_pos = self._notch_target
            self._timer.stop()
        else:
            self._notch_pos += diff * step
        self.update()

    def paintEvent(self, a0: QPaintEvent | None) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        track_rect = QRectF(0, 0, self.width(), self.height())
        track_color = QColor("#4A4D50") if self._dark_mode else QColor("#D3CFC7")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(track_rect, self.height() / 2, self.height() / 2)

        notch_d = self.height() - 4
        travel = self.width() - notch_d - 4
        notch_x = 2 + travel * self._notch_pos
        notch_rect = QRectF(notch_x, 2, notch_d, notch_d)

        notch_color = QColor("#8A8D90") if self._dark_mode else QColor("#B0ABA1")
        painter.setBrush(notch_color)
        painter.drawEllipse(notch_rect)

        painter.setPen(QColor("#DCE4EE") if self._dark_mode else QColor("#5A5650"))
        font = QFont(self.font())
        font.setPixelSize(9)
        font.setBold(True)
        painter.setFont(font)
        label = "D" if self._dark_mode else "L"
        painter.drawText(notch_rect, Qt.AlignmentFlag.AlignCenter, label)


# Drag & Drop Widgets
class DropBox(QFrame):

    def __init__(self, title: str, extensions: tuple[str, ...], parent=None):
        super().__init__(parent)
        self.extensions = extensions
        self.path: str | None = None

        self._placeholder = title

        self.setObjectName("dropBox")
        self.setAcceptDrops(True)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedHeight(60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        self._path_label = QLabel(self._placeholder)
        self._path_label.setObjectName("dropBoxPath")
        self._path_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._path_label.setWordWrap(False)
        self._path_label.setFont(QFont("Segoe UI", 10))
        self._path_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

        layout.addWidget(self._path_label, stretch=1)

    def _extract_valid_path(self, mime: QMimeData | None) -> str | None:
        if mime is None or not mime.hasUrls():
            return None
        urls = mime.urls()
        if len(urls) != 1:
            return None
        local_path = urls[0].toLocalFile()
        if not local_path or not os.path.isfile(local_path):
            return None
        if not local_path.lower().endswith(self.extensions):
            return None
        return local_path

    def dragEnterEvent(self, a0: QDragEnterEvent | None) -> None:
        if a0 is not None and self._extract_valid_path(a0.mimeData()):
            self._set_active(True)
            a0.acceptProposedAction()
        elif a0 is not None:
            a0.ignore()

    def dragLeaveEvent(self, a0: QDragLeaveEvent | None) -> None:
        self._set_active(False)

    def dropEvent(self, a0: QDropEvent | None) -> None:
        if a0 is None:
            return
        path = self._extract_valid_path(a0.mimeData())
        self._set_active(False)
        if path:
            self.path = path
            self._set_filename_text(os.path.basename(path))
            a0.acceptProposedAction()
        else:
            a0.ignore()

    def clear(self):
        self.path = None
        self._path_label.setText(self._placeholder)

    def _set_filename_text(self, filename: str):
        metrics = self._path_label.fontMetrics()
        available = max(self.width() - 20, 40)
        elided = metrics.elidedText(filename, Qt.TextElideMode.ElideMiddle, available)
        self._path_label.setText(elided)

    def _set_active(self, active: bool):
        self.setObjectName("dropBoxActive" if active else "dropBox")
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)
        self.update()


# Main Window
class MainWindow(QMainWindow):
    def __init__(self, app: QApplication):
        super().__init__()
        self._app = app
        self.setWindowTitle("WeightsUtility3")
        self.setMinimumSize(360, 256)
        self.resize(1024, 512)
        self._build_ui()

    # UI construction
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_left_panel(), stretch=1)
        root_layout.addWidget(self._build_center_panel(), stretch=1)
        root_layout.addWidget(self._build_right_panel(), stretch=1)

        self._refresh_table()   # show any rows already saved today

    # Build Left Panel
    def _build_left_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("leftPanel")
        panel.setMaximumWidth(260)   # left panel never grows wider than this

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(0)

        # Title
        title = QLabel("Weights Utility")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        layout.addWidget(title)

        # Credits
        credits = QLabel("By Callum Cross")
        credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        credits.setFont(QFont("Segoe UI", 10))
        credits.setStyleSheet("color: #AAAAAA; margin-bottom: 8px;")
        layout.addWidget(credits)

        # Theme toggle
        self.theme_toggle = ThemeToggle(dark_mode=True)
        self.theme_toggle.toggled.connect(self._on_theme_toggled)
        layout.addWidget(self.theme_toggle, alignment=Qt.AlignmentFlag.AlignHCenter)

        layout.addSpacing(16)

        # Toggles
        self.toggle_weight_sheet = ToggleSwitch("Weight Sheet")
        self.toggle_stickers = ToggleSwitch("Stickers")
        self.toggle_hsheet = ToggleSwitch("HSheet")
        self.toggle_hstickers = ToggleSwitch("HStickers")

        for tog in (self.toggle_weight_sheet, self.toggle_stickers, self.toggle_hsheet, self.toggle_hstickers):
            layout.addWidget(tog)
            layout.addSpacing(12)

        layout.addStretch()

        # Go Button
        self.go_button = QPushButton("Go")
        self.go_button.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.go_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.go_button.setFixedHeight(42)
        self.go_button.clicked.connect(self._execute)
        layout.addWidget(self.go_button)

        return panel

    # Bold label helper
    def _bold_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        return label

    # Build Central Panel
    def _build_center_panel(self) -> QWidget:
        center_panel = QFrame()
        center_panel.setObjectName("center_panel")

        layout = QVBoxLayout(center_panel)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(12)

        # Title
        center_title = QLabel("H Sheet")
        center_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center_title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(center_title)

        # Box 1: H Ki Totals
        box1 = QFrame()
        box1.setObjectName("centerBox")
        box1_layout = QVBoxLayout(box1)
        box1_layout.setContentsMargins(12, 12, 12, 12)
        box1_layout.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(8)

        row.addWidget(self._bold_label("KI Total:"))
        row.addStretch()                          # pushes the spin box to the right

        self.h_ki_spin = QSpinBox()
        self.h_ki_spin.setRange(0, 99999)         # max 5 digits
        self.h_ki_spin.setSingleStep(50)
        self.h_ki_spin.setFixedWidth(75)          # wide enough for 5 digits plus arrows
        self.h_ki_spin.setFocusPolicy(Qt.FocusPolicy.ClickFocus)  # no focus ring at startup
        row.addWidget(self.h_ki_spin)

        box1_layout.addLayout(row)

        # Second row: two label + spin box pairs side by side (max 3 digits)
        row2 = QHBoxLayout()
        row2.setSpacing(8)

        row2.addWidget(self._bold_label("CHEP:"))
        self.h_spin_2 = QSpinBox()
        self.h_spin_2.setRange(0, 99)             # max 3 digits
        self.h_spin_2.setSingleStep(1)
        self.h_spin_2.setFixedWidth(40)           # wide enough for 3 digits plus arrows
        self.h_spin_2.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        row2.addWidget(self.h_spin_2)

        row2.addStretch()                         # spreads the two pairs apart

        row2.addWidget(self._bold_label("LOSCAM:"))
        self.h_spin_3 = QSpinBox()
        self.h_spin_3.setRange(0, 99)
        self.h_spin_3.setSingleStep(1)
        self.h_spin_3.setFixedWidth(40)
        self.h_spin_3.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        row2.addWidget(self.h_spin_3)

        box1_layout.addLayout(row2)

        # Box 2: sized to its contents
        box2 = QFrame()
        box2.setObjectName("centerBox")
        box2_layout = QVBoxLayout(box2)
        box2_layout.setContentsMargins(12, 12, 12, 12)
        box2_layout.setSpacing(8)
        # Maxi Total: spin box on the left, label on the right
        maxi_row = QHBoxLayout()
        maxi_row.setSpacing(8)

        self.maxi_total_spin = QSpinBox()
        self.maxi_total_spin.setRange(0, 99999)       # max 5 digits
        self.maxi_total_spin.setSingleStep(50)
        self.maxi_total_spin.setFixedWidth(90)
        self.maxi_total_spin.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        maxi_row.addWidget(self._bold_label("Maxi Total:"))
        maxi_row.addStretch()                         # pushes the spin box to the right
        maxi_row.addWidget(self.maxi_total_spin)

        box2_layout.addLayout(maxi_row)

        # Box 3: takes all remaining space
        box3 = QFrame()
        box3.setObjectName("centerBox")
        box3.setMinimumHeight(120)
        box3_layout = QVBoxLayout(box3)
        box3_layout.setContentsMargins(12, 12, 12, 12)
        box3_layout.setSpacing(8)
        # Entry row: Variety (dropdown), OrderQTY (numbers only), PalletType (dropdown), then +
        entry_row = QHBoxLayout()
        entry_row.setSpacing(4)

        self.variety_combo = QComboBox()
        self.variety_combo.addItems(VARIETIES)
        self.variety_combo.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        entry_row.addWidget(self.variety_combo)

        self.order_qty_edit = QLineEdit()
        self.order_qty_edit.setPlaceholderText("OrderQTY")
        self.order_qty_edit.setValidator(QIntValidator(0, 99999))   # integers only
        self.order_qty_edit.setMinimumWidth(30)
        self.order_qty_edit.returnPressed.connect(self._add_entry)  # Enter also adds
        entry_row.addWidget(self.order_qty_edit)

        self.pallet_combo = QComboBox()
        self.pallet_combo.addItems(PALLET_TYPES)
        self.pallet_combo.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        entry_row.addWidget(self.pallet_combo)

        self.add_button = QPushButton("+")
        self.add_button.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.add_button.setFixedSize(28, 28)
        self.add_button.setStyleSheet("padding: 0px;")
        self.add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_button.clicked.connect(self._add_entry)
        entry_row.addWidget(self.add_button)

        box3_layout.addLayout(entry_row)

        # Table showing today's database rows (no Time column)
        self.table = QTableWidget(0, len(FIELDS) - 1)
        self.table.setObjectName("dataTable")
        self.table.setHorizontalHeaderLabels(FIELDS[1:])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        v_header = self.table.verticalHeader()
        if v_header is not None:
            v_header.setVisible(False)
        h_header = self.table.horizontalHeader()
        if h_header is not None:
            h_header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        box3_layout.addWidget(self.table, stretch=1)

        layout.addWidget(box1, stretch=0)
        layout.addWidget(box2, stretch=0)
        layout.addWidget(box3, stretch=1)

        return center_panel

    # Build Right Panel
    def _build_right_panel(self) -> QWidget:
        outer = QFrame()
        outer.setObjectName("rightOuter")
        outer.setMaximumWidth(320)   # right panel never grows wider than this

        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(24, 24, 24, 24)

        inner = QFrame()
        inner.setObjectName("rightInner")
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(12, 12, 12, 12)
        inner_layout.setSpacing(8)

        # Terminal Area
        self.terminal = QLabel()
        self.terminal.setObjectName("terminal")
        self.terminal.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.terminal.setWordWrap(True)
        self.terminal.setFont(QFont("Consolas", 10))
        self.terminal.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        inner_layout.addWidget(self.terminal, stretch=1)

        # Drag & Drop
        drop_row = QHBoxLayout()
        drop_row.setSpacing(8)

        self.excel_drop = DropBox(".xls", (".xls", ".xlsx"))
        self.pdf_drop = DropBox(".pdf", (".pdf",))

        drop_row.addWidget(self.excel_drop)
        drop_row.addWidget(self.pdf_drop)
        inner_layout.addLayout(drop_row)

        outer_layout.addWidget(inner)
        return outer

    # Theme handling
    def _on_theme_toggled(self, is_dark: bool):
        self._app.setStyleSheet(DARK_STYLESHEET if is_dark else LIGHT_STYLESHEET)

    # Database entry + table
    def _add_entry(self):
        order_qty = self.order_qty_edit.text().strip()
        if not order_qty:
            self.order_qty_edit.setFocus()           # quantity is required
            return
        try:
            save_row(
                self.variety_combo.currentText(),
                int(order_qty),
                self.pallet_combo.currentText(),
            )
        except OSError as e:
            self._log(f"ERROR: could not save entry: {e}")
            return
        self.order_qty_edit.clear()                  # dropdowns keep their selection
        self.order_qty_edit.setFocus()               # ready for the next entry
        self._refresh_table()

    def _refresh_table(self):
        rows = read_today()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                self.table.setItem(r, c, QTableWidgetItem(value))
        self.table.scrollToBottom()                  # newest entry visible

    # Clear spin box focus when clicking empty window space
    def mousePressEvent(self, a0: QMouseEvent | None) -> None:
        focused = self.focusWidget()
        if focused is not None:
            focused.clearFocus()
        super().mousePressEvent(a0)

    # Path and execution logic
    def _log(self, message: str):
        current = self.terminal.text()
        self.terminal.setText((current + "\n" + message).strip())

    def _execute(self):
        self.h_ki_spin.clearFocus()
        self.terminal.setText("")
        self.go_button.setEnabled(False)
        QApplication.processEvents()

        try:
            self._log(f"Working dir: {os.getcwd()}")
            QApplication.processEvents()

            if self.toggle_weight_sheet.isChecked():
                if self.excel_drop.path:
                    self._log(f"Entering modify_excel… (source: {self.excel_drop.path})")
                else:
                    self._log("Entering modify_excel… (source: Downloads, default)")
                QApplication.processEvents()
                modify_excel(path=self.excel_drop.path)
                self._log("Spreadsheet done.")
                QApplication.processEvents()

            if self.toggle_stickers.isChecked():
                if self.pdf_drop.path:
                    self._log(f"Entering modify_pdf… (source: {self.pdf_drop.path})")
                else:
                    self._log("Entering modify_pdf… (source: Downloads, default)")
                QApplication.processEvents()
                modify_pdf(path=self.pdf_drop.path)
                self._log("Stickers done.")
                QApplication.processEvents()

        except Exception as e:  # noqa: BLE001
            self._log(f"ERROR: {type(e).__name__}: {e}")

        finally:
            self._log("Done.")
            self.go_button.setEnabled(True)

# Entry point
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLESHEET)
    app.setDesktopFileName("WeightsUtility3")
    app.setWindowIcon(QIcon(resource_path("weightsutility3.png")))
    window = MainWindow(app)
    window.show()
    sys.exit(app.exec())
