#!/usr/bin/env python3
"""Focused check that Miso's floating window is a tool/utility window."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import Qt
import miso


class Pinned:
    _pinned = True
    click = False


class ClickThrough:
    _pinned = False
    click = True


def main():
    pinned = miso.Controller.flags(Pinned())
    assert (pinned & Qt.WindowType.Tool) == Qt.WindowType.Tool, "tool window type missing"
    assert pinned & Qt.WindowType.FramelessWindowHint, "frameless flag lost"
    assert pinned & Qt.WindowType.WindowStaysOnTopHint, "always-on-top flag lost"

    click = miso.Controller.flags(ClickThrough())
    assert (click & Qt.WindowType.Tool) == Qt.WindowType.Tool, "tool window type missing"
    assert click & Qt.WindowType.WindowTransparentForInput, "click-through flag lost"
    assert not (click & Qt.WindowType.WindowStaysOnTopHint), "unexpected always-on-top"

    print("PASS: tool-window flags preserve frameless, pin and click-through")
    return 0


if __name__ == "__main__":
    sys.exit(main())
