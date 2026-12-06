#!/usr/bin/env python3
"""Focused checks for v0.7.1 EWMH task-manager exclusion.

Runs on a real X11/XWayland session and asks the independent xprop tool
whether the live companion window carries _NET_WM_STATE_SKIP_TASKBAR and
_NET_WM_STATE_SKIP_PAGER (the properties KWin uses to keep a window out
of the task manager, the pager and Alt+Tab, and which it re-reads after
a Plasma Shell restart). The states must survive:

  1. first show            2. a hide/show cycle     3. always-on-top toggles
  4. click-through toggles 5. resizing (re-assert timer path)

The existing Tool/UTILITY window type and Alt+Tab exclusion stay intact,
and _NET_WM_STATE_ABOVE must survive our merge so always-on-top keeps
working. Skips (exit 0) when no X server or no xprop is available.
"""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if not os.environ.get("DISPLAY"):
    print("SKIP: no X11/XWayland DISPLAY; EWMH states do not apply")
    sys.exit(0)
os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="miso-taskbar-")

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor
from PySide6.QtQuick import QQuickWindow
from PySide6.QtWidgets import QApplication

import miso

SKIP_ATOMS = ("_NET_WM_STATE_SKIP_TASKBAR", "_NET_WM_STATE_SKIP_PAGER")


def xprop(wid, prop):
    out = subprocess.run(["xprop", "-id", hex(wid), prop],
                         capture_output=True, text=True, timeout=10)
    if out.returncode != 0:
        raise RuntimeError(f"xprop {prop} failed: {out.stderr.strip()}")
    return out.stdout


def state_atoms(wid):
    line = xprop(wid, "_NET_WM_STATE")
    m = re.search(r"=\s*(.*)", line, re.S)
    if not m or m.group(1).strip() == "not found.":
        return set()
    return {a.strip() for a in m.group(1).replace("\n", " ").split(",")}


def check(wid, stage, want_above):
    atoms = state_atoms(wid)
    for atom in SKIP_ATOMS:
        assert atom in atoms, f"{stage}: {atom} missing from {atoms or '{}'}"
    if want_above:
        assert "_NET_WM_STATE_ABOVE" in atoms, \
            f"{stage}: _NET_WM_STATE_ABOVE clobbered by the merge: {atoms}"


def pump(app, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)


def main():
    if not shutil_which("xprop"):
        print("SKIP: xprop not installed; cannot verify window properties")
        return 0
    app = QApplication(sys.argv[:1])
    app.setOrganizationName("TheSummerTriangle")
    app.setApplicationName("MisoTaskbarTest")
    if app.platformName() != "xcb":
        print(f"SKIP: Qt platform is {app.platformName()}, not xcb")
        return 0
    QQuickWindow.setDefaultAlphaBuffer(True)
    skip = miso.X11Skip()
    if skip.dpy is None:
        print("SKIP: X11Skip could not open the display")
        return 0
    view = miso.CompanionView(skip)
    view.setColor(QColor("transparent"))
    view.setResizeMode(miso.QQuickView.ResizeMode.SizeRootObjectToView)
    controller = miso.Controller(app, view, miso.QSettings())
    view.rootContext().setContextProperty("companion", controller)
    view.setSource(QUrl.fromLocalFile(str(miso.BASE / "contents/ui" / "Companion.qml")))
    if view.status() == miso.QQuickView.Status.Error:
        for error in view.errors():
            print("QML ERROR:", error.toString(), file=sys.stderr)
        return 1
    view.resize(300, 210)
    controller.setRoaming(False)
    view.setFlags(controller.flags())
    view.show()
    pump(app, 0.8)
    wid = int(view.winId())

    assert "_NET_WM_WINDOW_TYPE_UTILITY" in xprop(wid, "_NET_WM_WINDOW_TYPE"), \
        "utility window type lost: Alt+Tab exclusion regressed"
    check(wid, "first show", want_above=True)

    # EWMH properties live on the window, so KWin re-reads them when a
    # Plasma Shell restart re-manages it; a hide/show cycle is the
    # client-side equivalent of that property survival.
    view.hide()
    pump(app, 0.3)
    view.show()
    pump(app, 0.8)
    check(int(view.winId()), "after hide/show", want_above=True)

    # Always-on-top toggle: Qt recreates the native window; our merge must
    # keep both skip states and Qt's _NET_WM_STATE_ABOVE.
    controller.setPinned(False)
    pump(app, 0.5)
    controller.setPinned(True)
    pump(app, 0.8)
    check(int(view.winId()), "after always-on-top toggles", want_above=True)

    controller.setClickThrough(True)
    pump(app, 0.8)
    check(int(view.winId()), "after click-through on", want_above=False)
    controller.setClickThrough(False)
    pump(app, 0.8)
    check(int(view.winId()), "after click-through off", want_above=True)

    controller.resizePet(320, 240)
    pump(app, 1.0)  # past the 350ms re-assert debounce
    check(int(view.winId()), "after resize", want_above=True)
    assert (view.width(), view.height()) == (320, 240), "resize lost"
    assert view.isVisible(), "window no longer visible"
    assert view.rootObject() is not None, "QML root gone"

    print("PASS: skip-taskbar/skip-pager survive show, hide/show, pin, click-through and resize")
    print(f"      (system tray available: {miso.QSystemTrayIcon.isSystemTrayAvailable()})")
    view.setSource(QUrl())  # unbind the QML root before the controller is collected
    view.destroy()
    return 0


def shutil_which(name):
    import shutil
    return shutil.which(name)


if __name__ == "__main__":
    sys.exit(main())
