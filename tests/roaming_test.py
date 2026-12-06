#!/usr/bin/env python3
"""Focused checks for v0.7.0 desktop roaming.

Part 1 (pure geometry): pick_roam_target keeps the whole companion window
inside the screen's available geometry, respects panels, negative screen
origins and out-of-bounds starts, moves in a consistent direction and
declines when there is no useful step.
Part 2 (offscreen Qt): a real miso.Controller with Companion.qml loaded is
asked to roam; the actual window position moves and stays inside the
available geometry while the walk animation is active.

Run headless: python3 tests/roaming_test.py
"""
import os
import random
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QRect, QPoint, QUrl
from PySide6.QtGui import QColor
from PySide6.QtQuick import QQuickView, QQuickWindow
from PySide6.QtWidgets import QApplication

import miso


def inside(rect, avail, w, h):
    return (avail.x() <= rect.x() and avail.y() <= rect.y()
            and rect.x() + w <= avail.x() + avail.width()
            and rect.y() + h <= avail.y() + avail.height())


def geometry_checks():
    w, h = 300, 210
    cases = [
        QRect(0, 35, 1920, 1045),        # panel docked on top
        QRect(0, 0, 1920, 1045),         # panel docked at bottom
        QRect(-1920, 0, 1920, 1080),     # monitor left of the primary
        QRect(100, 100, 800, 600),       # small windowed geometry
    ]
    steps = 0
    for avail in cases:
        for seed in range(400):
            rng = random.Random(seed)
            x = rng.randint(avail.x() - 60, avail.right() - w + 60)
            y = rng.randint(avail.y() - 60, avail.bottom() - h + 60)
            result = miso.pick_roam_target(x, y, w, h, avail, rng)
            if result is None:
                continue
            tx, ty, direction, dist = result
            steps += 1
            assert inside(QRect(tx, ty, w, h), avail, w, h), \
                f"target outside available geometry: {avail} -> {(tx, ty)}"
            assert dist >= 40, "step below the minimum distance"
            assert (tx - x) * direction >= 40, "direction disagrees with travel"
            assert avail.y() <= ty <= avail.y() + avail.height() - h
            if avail.y() <= y <= avail.y() + avail.height() - h:
                assert ty == y, "y should stay put while walking the floor line"
    assert steps > 500, f"only {steps} roam steps generated; clamping is wrong"

    tight = QRect(0, 0, 320, 1080)  # only 20px of horizontal span
    assert miso.pick_roam_target(10, 400, w, h, tight, random.Random(1)) is None
    tall = QRect(0, 0, 1920, 1080)
    assert miso.pick_roam_target(10, 400, w, 1200, tall, random.Random(1)) is None
    print("PASS: roam targets stay inside available geometry (panels, edges, origins)")


def live_move_check():
    os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="miso-roam-")
    QApplication.setOrganizationName("TheSummerTriangle.RoamTest")
    QApplication.setApplicationName("MisoRoamTest")
    QQuickWindow.setDefaultAlphaBuffer(True)
    app = QApplication(sys.argv[:1])
    view = QQuickView()
    view.setColor(QColor("transparent"))
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    controller = miso.Controller(app, view, miso.QSettings())
    view.rootContext().setContextProperty("companion", controller)
    view.setSource(QUrl.fromLocalFile(str(miso.BASE / "contents/ui" / "Companion.qml")))
    if view.status() == QQuickView.Status.Error:
        for error in view.errors():
            print("QML ERROR:", error.toString(), file=sys.stderr)
        return False
    view.resize(300, 210)
    view.setPosition(200, 200)
    view.show()
    deadline = time.monotonic() + 1.0
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    start = view.position()
    screen = app.primaryScreen()
    avail = screen.availableGeometry()

    controller.roamTick()
    if not controller._roamActive:
        print("FAIL: roamTick declined to move the window", file=sys.stderr)
        return False
    root = view.rootObject()
    if not root.property("roamBlocked"):
        print("FAIL: walk state not active during roaming", file=sys.stderr)
        return False
    deadline = time.monotonic() + 12.0
    while controller._roamActive and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)
    if controller._roamActive:
        print("FAIL: roam animation did not finish in time", file=sys.stderr)
        return False
    end = view.position()
    moved = (end - start).manhattanLength()
    if moved < 40:
        print(f"FAIL: window moved only {moved}px", file=sys.stderr)
        return False
    if not inside(QRect(end.x(), end.y(), view.width(), view.height()), avail, view.width(), view.height()):
        print(f"FAIL: final position {end} outside {avail}", file=sys.stderr)
        return False
    time.sleep(0.1)
    app.processEvents()
    if root.property("roamBlocked"):
        print("FAIL: walk state still active after roaming ended", file=sys.stderr)
        return False

    controller.setRoaming(False)
    if controller.roam_timer.isActive():
        print("FAIL: disabling roaming left the timer armed", file=sys.stderr)
        return False
    saved = miso.QSettings()
    saved.sync()
    if saved.value("roaming", True, type=bool):
        print("FAIL: roaming toggle not persisted", file=sys.stderr)
        return False
    view.setPosition(640, 480)
    controller.roamTick()
    app.processEvents()
    if controller._roamActive:
        print("FAIL: roamTick moved the window while roaming was disabled", file=sys.stderr)
        return False
    print(f"PASS: window moved {moved}px to {end}, stayed in bounds, toggle gates roaming")
    return True


def main():
    geometry_checks()
    return 0 if live_move_check() else 1


if __name__ == "__main__":
    sys.exit(main())
