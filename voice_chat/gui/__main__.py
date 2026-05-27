"""Allow `python -m voice_chat.gui` to launch the desktop app."""
import sys
from PyQt6.QtWidgets import QApplication
from .main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Voice Chat")
    app.setOrganizationName("VoiceChat")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
