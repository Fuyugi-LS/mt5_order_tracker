"""Pure GUI layer — no business logic, no MT5 knowledge.

Wire behavior from outside:
    win = Base()
    win.on_start = callable()
    win.on_stop  = callable()
    win.on_quit  = callable()
"""
from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QTextCursor
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

_DEFAULT_MT5_PATH = ""


class Base(QMainWindow):
    on_start: Optional[Callable[[], None]] = None
    on_stop:  Optional[Callable[[], None]] = None
    on_quit:  Optional[Callable[[], None]] = None

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        self.setWindowTitle("MT5 Order Tracker")
        self.setMinimumSize(620, 520)

        root = QWidget()
        self.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        # ── Config ────────────────────────────────────────────────────────────
        grp_cfg = QGroupBox("Config")
        gl = QVBoxLayout(grp_cfg)

        gl.addWidget(QLabel("MT5 Terminal Path"))
        path_row = QHBoxLayout()
        self.e_path = QLineEdit(_DEFAULT_MT5_PATH)
        path_row.addWidget(self.e_path)
        btn_browse = QPushButton("Browse")
        btn_browse.setFixedWidth(72)
        btn_browse.clicked.connect(self._browse_path)
        path_row.addWidget(btn_browse)
        gl.addLayout(path_row)

        fields_row = QHBoxLayout()
        fields_row.addWidget(QLabel("Ticket ID"))
        self.e_ticket = QLineEdit()
        self.e_ticket.setFixedWidth(110)
        self.e_ticket.setPlaceholderText("e.g. 123456789")
        fields_row.addWidget(self.e_ticket)
        fields_row.addSpacing(20)
        fields_row.addWidget(QLabel("SL"))
        self.e_sl = QLineEdit()
        self.e_sl.setFixedWidth(90)
        self.e_sl.setPlaceholderText("0.00000")
        fields_row.addWidget(self.e_sl)
        fields_row.addSpacing(20)
        fields_row.addWidget(QLabel("TP"))
        self.e_tp = QLineEdit()
        self.e_tp.setFixedWidth(90)
        self.e_tp.setPlaceholderText("0.00000")
        fields_row.addWidget(self.e_tp)
        fields_row.addStretch()
        gl.addLayout(fields_row)
        lay.addWidget(grp_cfg)

        # ── Controls ──────────────────────────────────────────────────────────
        grp_ctrl = QGroupBox("Controls")
        cl = QHBoxLayout(grp_ctrl)
        self.btn_start = QPushButton("Start")
        self.btn_start.setFixedWidth(80)
        self.btn_start.clicked.connect(self._clicked_start)
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.setFixedWidth(80)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._clicked_stop)
        self.lbl_status = QLabel("Idle")
        cl.addWidget(self.btn_start)
        cl.addWidget(self.btn_stop)
        cl.addSpacing(16)
        cl.addWidget(QLabel("Status:"))
        cl.addWidget(self.lbl_status)
        cl.addStretch()
        lay.addWidget(grp_ctrl)

        # ── Log ───────────────────────────────────────────────────────────────
        grp_log = QGroupBox("Log")
        ll = QVBoxLayout(grp_log)
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Consolas", 9))
        self.log_view.setStyleSheet(
            "QTextEdit { background:#1e1e1e; color:#d4d4d4; border:none; }"
        )
        self.log_view.document().setMaximumBlockCount(500)
        ll.addWidget(self.log_view)
        lay.addWidget(grp_log, stretch=1)

    # ── Internal slots ────────────────────────────────────────────────────────

    def _browse_path(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select MT5 Terminal Executable",
            self.e_path.text(),
            "Executable (*.exe)",
        )
        if path:
            self.e_path.setText(path)

    def _clicked_start(self) -> None:
        if self.on_start:
            self.on_start()

    def _clicked_stop(self) -> None:
        if self.on_stop:
            self.on_stop()

    def closeEvent(self, event) -> None:
        event.ignore()
        if self.on_quit:
            self.on_quit()
        else:
            QApplication.instance().quit()

    # ── Public API ────────────────────────────────────────────────────────────

    def set_running(self, running: bool) -> None:
        self.btn_start.setEnabled(not running)
        self.btn_stop.setEnabled(running)
        self.e_path.setEnabled(not running)
        self.e_ticket.setEnabled(not running)
        self.e_sl.setEnabled(not running)
        self.e_tp.setEnabled(not running)

    def set_status(self, text: str) -> None:
        self.lbl_status.setText(text)

    def clear_log(self) -> None:
        self.log_view.clear()

    def append_log(self, line: str) -> None:
        self.log_view.append(line)
        self.log_view.moveCursor(QTextCursor.MoveOperation.End)

    @property
    def current_mt5_path(self) -> str:
        return self.e_path.text().strip()

    @property
    def current_ticket(self) -> str:
        return self.e_ticket.text().strip()

    @property
    def current_sl(self) -> str:
        return self.e_sl.text().strip()

    @property
    def current_tp(self) -> str:
        return self.e_tp.text().strip()
