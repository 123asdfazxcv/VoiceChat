"""Launcher entry point for Voice Chat .exe"""
import atexit
import glob
import os
import sys
import tempfile

# Add tools dir to path for imports
_tools_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _tools_dir not in sys.path:
    sys.path.insert(0, _tools_dir)


def _cleanup_temp_files():
    """Remove leftover TTS and cover temp files on exit."""
    tmpdir = tempfile.gettempdir()
    patterns = [os.path.join(tmpdir, p) for p in ("tmp*.wav", "vc_cover_*.jpg", "vc_thumb_*.jpg")]
    for pattern in patterns:
        for path in glob.glob(pattern):
            try:
                os.unlink(path)
            except OSError:
                pass


atexit.register(_cleanup_temp_files)

# Set HF mirror for faster model download in China
if "HF_ENDPOINT" not in os.environ:
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from PyQt6.QtWidgets import QApplication
from voice_chat.gui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Voice Chat")
    app.setOrganizationName("VoiceChat")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
