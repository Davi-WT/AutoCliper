import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtWidgets import QApplication

from autocliper.controller import AutoCliper
from autocliper.ui.styles import STYLE, dark_palette


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("AutoCliper")
    application.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    application.setStyle("Fusion")
    application.setPalette(dark_palette())
    application.setStyleSheet(STYLE)
    try:
        log_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
        log_dir.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(log_dir / "autocliper.log", maxBytes=512_000, backupCount=1, encoding="utf-8")
        logging.basicConfig(level=logging.INFO, handlers=[handler])
    except OSError:
        logging.basicConfig(level=logging.INFO)
    window = AutoCliper()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
