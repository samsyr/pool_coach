"""Configure the Linux OpenCV wheel before HighGUI creates its first window."""

import os
import sys
from pathlib import Path

import cv2

__all__ = ["cv2"]

if sys.platform.startswith("linux"):
    qt = Path(cv2.__file__).parent / "qt"
    if (qt / "plugins/platforms/libqxcb.so").is_file():
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
        # The wheel sets this variable even when it ships no fonts.
        fonts = qt / "fonts"
        if os.environ.get("QT_QPA_FONTDIR") == str(fonts) and not fonts.is_dir():
            for directory in ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu"):
                if Path(directory, "DejaVuSans.ttf").is_file():
                    os.environ["QT_QPA_FONTDIR"] = directory
                    break
