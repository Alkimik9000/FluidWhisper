"""CLI entry point for FluidVoice-Linux."""

from __future__ import annotations

import argparse
import logging
import signal
import sys

from PySide6.QtWidgets import QApplication

from fluidvoice_linux.app import FluidVoiceApp


def main() -> int:
    parser = argparse.ArgumentParser(description="FluidVoice-Linux voice dictation app")
    parser.add_argument("--settings", action="store_true", help="Open the Settings window on launch")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    qt_app = QApplication(sys.argv)
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    app = FluidVoiceApp(qt_app)
    app.start(show_settings=args.settings)
    return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
