"""
MT5 Order Tracker — GUI entry point.

Run:
    python order_tracker.py
"""

import signal
import subprocess
import sys
from pathlib import Path
from typing import Optional

from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from src.gui import Base
from src.worker import MonitorWorker

_BASE = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
_ICON = str(_BASE / "assets" / "icon.ico")
_POPUP_SCRIPT = str(_BASE / "src" / "error_popup.py")
_child_procs: set[subprocess.Popen] = set()


def spawn_error(message: str) -> None:
    """Launch error_popup.py as a real new OS process — own PID, own window."""
    proc = subprocess.Popen(
        [sys.executable, _POPUP_SCRIPT, message],
        close_fds=True,
    )
    _child_procs.add(proc)


def _kill_children() -> None:
    for proc in list(_child_procs):
        if proc.poll() is None:
            proc.terminate()
    _child_procs.clear()


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    if Path(_ICON).exists():
        app.setWindowIcon(QIcon(_ICON))
    signal.signal(signal.SIGINT, lambda *_: app.quit())

    # Keep Python's signal handler alive so Ctrl-C is processed.
    heartbeat = QTimer()
    heartbeat.start(200)
    heartbeat.timeout.connect(lambda: None)

    window = Base()
    worker_ref: list[Optional[MonitorWorker]] = [None]

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def start() -> None:
        mt5_path = window.current_mt5_path
        ticket_str = window.current_ticket
        sl_str = window.current_sl
        tp_str = window.current_tp

        if not mt5_path:
            spawn_error("MT5 path is required.")
            return

        try:
            ticket = int(ticket_str)
        except ValueError:
            spawn_error(f"Invalid ticket ID: {ticket_str!r}")
            return

        try:
            sl = float(sl_str)
        except ValueError:
            spawn_error(f"Invalid SL value: {sl_str!r}")
            return

        try:
            tp = float(tp_str)
        except ValueError:
            spawn_error(f"Invalid TP value: {tp_str!r}")
            return

        window.clear_log()
        w = MonitorWorker(mt5_path, ticket, sl, tp)
        worker_ref[0] = w
        w.log_message.connect(window.append_log)
        w.status_changed.connect(window.set_status)
        w.error.connect(on_error)
        w.finished.connect(on_thread_done)
        w.finished_ok.connect(on_finished_ok)

        window.set_running(True)
        w.start()

    def stop() -> None:
        w = worker_ref[0]
        if w is not None:
            w.stop()
            w.wait(6000)
            worker_ref[0] = None
        window.set_running(False)
        window.set_status("Stopped")

    def on_error(msg: str) -> None:
        import datetime

        _tz_th = datetime.timezone(datetime.timedelta(hours=7))
        ts = datetime.datetime.now(_tz_th).strftime("%Y-%m-%d %H:%M:%S+7")
        window.append_log(f"[{ts}] [ERROR] {msg}")
        stop()
        spawn_error(msg)

    def on_thread_done() -> None:
        worker_ref[0] = None
        window.set_running(False)

    def on_finished_ok() -> None:
        window.append_log("Monitoring complete — order is closed.")

    def quit_app() -> None:
        stop()
        _kill_children()
        app.quit()

    # ── Wire hooks ────────────────────────────────────────────────────────────

    window.on_start = start
    window.on_stop = stop
    window.on_quit = quit_app

    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
