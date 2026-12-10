#!/usr/bin/env python3
"""HyperDow11 Fluent Desktop UI Entrypoint (PySide6-Fluent-Widgets — WinUI 3 style)."""

from __future__ import annotations

import ctypes
import os
import sys


def launch_gui() -> int:
    os.environ.setdefault("QT_API", "pyside6")

    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        from qfluentwidgets import Theme, setTheme
    except ImportError as exc:
        print("[ERROR] Missing GUI dependency: PySide6-Fluent-Widgets.")
        print("        Run setup_gui.cmd or: py -3 -m pip install -r requirements.txt")
        print(f"        Detail: {exc}")
        return 1

    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("lehieira.hyperdow11.fluent.v1")
        except Exception:
            pass

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    setTheme(Theme.AUTO)

    from hyperdow11.gui.window import HyperDow11Window

    window = HyperDow11Window(auto_probe=True)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(launch_gui())
