
import sys

from pathlib import Path

from PySide6.QtWidgets import QApplication

from interface.intelligence_window import (
    IntelligenceWindow
)


def main():

    app = QApplication(sys.argv)

    app.setApplicationName("NEXUS")

    app.setApplicationVersion("0.7.0")

    theme_path = (
        Path(__file__).resolve().parent
        / "interface"
        / "themes"
        / "dark.qss"
    )

    if theme_path.exists():

        app.setStyleSheet(
            theme_path.read_text(
                encoding="utf-8"
            )
        )

    window = IntelligenceWindow()

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":

    main()
