"""
Standalone error popup — launched as a real child process by order_tracker.

Usage:
    python src/error_popup.py <message text...>
"""

import sys

from PyQt6.QtWidgets import QApplication, QMessageBox


def main() -> None:
    message = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "An error occurred."
    app = QApplication(sys.argv)
    box = QMessageBox()
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle("MT5 Order Tracker")
    box.setText(message)
    box.setStandardButtons(QMessageBox.StandardButton.Ok)
    box.exec()


if __name__ == "__main__":
    main()
