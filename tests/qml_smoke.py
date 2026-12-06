#!/usr/bin/env python3
"""Headless Qt Quick smoke test for Miso v0.6.0.

Loads Companion.qml (which instantiates Pet, the rig, Settings and the menu)
and TreasurePanel.qml with sample inventory, then reports any QML load or
binding errors. Run with QT_QPA_PLATFORM=offscreen on a headless machine.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QObject, Property, Slot, Qt, QtMsgType, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView

BASE = Path(__file__).resolve().parent.parent
MESSAGES = []


def handler(mode, context, message):
    MESSAGES.append(message)


class CompanionStub(QObject):
    @Property(bool, constant=True)
    def trayAvailable(self):
        return False

    @Property(bool, constant=True)
    def pinned(self):
        return True

    @Property(bool, constant=True)
    def roaming(self):
        return True

    @Slot(bool)
    def setRoaming(self, value):
        pass

    @Slot()
    def moveWindow(self):
        pass

    @Slot(int, int)
    def resizePet(self, w, h):
        pass

    @Slot(bool)
    def setPinned(self, value):
        pass

    @Slot(bool)
    def setClickThrough(self, value):
        pass

    @Slot()
    def showPet(self):
        pass

    @Slot()
    def hidePet(self):
        pass

    @Slot()
    def quitPet(self):
        pass


class AwarenessStub(QObject):
    # Mirrors awareness.py's QML surface with everything neutral.
    @Property(bool, constant=True)
    def enabled(self):
        return True

    @Property(bool, constant=True)
    def timeEnabled(self):
        return True

    @Property(bool, constant=True)
    def seasonEnabled(self):
        return True

    @Property(bool, constant=True)
    def mediaEnabled(self):
        return False

    @Property(bool, constant=True)
    def genreEnabled(self):
        return True

    @Property(str, constant=True)
    def mediaStatus(self):
        return "unknown"

    @Slot(result="QVariantMap")
    def snapshot(self):
        return {}

    @Slot(bool)
    def setEnabled(self, value):
        pass

    @Slot(bool)
    def setTimeEnabled(self, value):
        pass

    @Slot(bool)
    def setSeasonEnabled(self, value):
        pass

    @Slot(bool)
    def setMediaEnabled(self, value):
        pass

    @Slot(bool)
    def setGenreEnabled(self, value):
        pass


def load(app, path, context=None, size=(300, 210), props=None):
    view = QQuickView()
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    if context:
        context(view)
    view.setSource(QUrl.fromLocalFile(str(path)))
    if view.status() == QQuickView.Status.Error:
        for error in view.errors():
            print("QML ERROR:", error.toString(), file=sys.stderr)
        return False
    root = view.rootObject()
    if root is not None and props:
        for key, value in props.items():
            root.setProperty(key, value)
    view.resize(*size)
    view.show()
    for _ in range(20):
        app.processEvents()
        time.sleep(0.01)
    return True


def svg_checks():
    # Every image asset, including the new miniature headphones, must parse.
    import xml.etree.ElementTree as ET
    svgs = sorted((BASE / "contents" / "images").rglob("*.svg"))
    assert len(svgs) >= 35, "image inventory unexpectedly small"
    for svg in svgs:
        try:
            ET.parse(svg)
        except ET.ParseError as error:
            print("SVG ERROR:", svg, error, file=sys.stderr)
            return False
    assert (BASE / "contents" / "images" / "prop-headphones.svg").exists(), \
        "the headphones artwork is missing"
    print("PASS: all %d SVG assets parse" % len(svgs))
    return True


def main():
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    # Keep the smoke test hermetic: never touch the real Miso settings.
    os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="miso-smoke-")
    QGuiApplication.setOrganizationName("TheSummerTriangle.SmokeTest")
    QGuiApplication.setApplicationName("MisoSmoke")
    qInstallMessageHandler(handler)
    app = QGuiApplication(sys.argv)

    ok = svg_checks()
    stub = CompanionStub()  # keep a Python reference alive for the context property
    aware = AwarenessStub()
    ok &= load(app, BASE / "contents/ui/Companion.qml",
               context=lambda view: (view.rootContext().setContextProperty("companion", stub),
                                     view.rootContext().setContextProperty("awareness", aware)))
    sample = ('{"version":1,"items":['
              '{"id":"book","acquiredAt":1700000000000,"favorite":true,"uses":3},'
              '{"id":"moonstone","acquiredAt":1700000500000,"favorite":false,"uses":0}]}')
    ok &= load(app, BASE / "contents/ui/TreasurePanel.qml",
               props={"inventory": sample}, size=(220, 160))
    ok &= load(app, BASE / "contents/ui/TreasurePanel.qml",
               props={"inventory": ""}, size=(420, 290))
    # Render the rig directly in the new gentle dance pose.
    ok &= load(app, BASE / "contents/ui/MisoRig.qml",
               props={"pose": "dance", "face": "happy", "animated": True}, size=(260, 234))

    bad = [m for m in MESSAGES
           if any(token in m for token in ("ReferenceError", "TypeError", "SyntaxError",
                                           "is not defined", "Cannot assign to non-existent",
                                           "Unable to assign"))]
    if bad:
        print("QML binding errors:", file=sys.stderr)
        for m in bad:
            print("  " + m, file=sys.stderr)
        ok = False

    if ok:
        print("PASS: Companion + TreasurePanel loaded and rendered without QML errors")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
