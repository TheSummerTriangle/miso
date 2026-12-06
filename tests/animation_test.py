#!/usr/bin/env python3
"""Offscreen behaviour test for the v0.9.1 animation rig.

Proves the three animation promises the source-level tests cannot:
breathing actually moves pixels, reduced motion is pixel-frozen, and pose
changes blend over time instead of snapping. Run with
QT_QPA_PLATFORM=offscreen.
"""
import hashlib
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QBuffer, QIODevice, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView

BASE = Path(__file__).resolve().parent.parent
MESSAGES = []


def handler(mode, context, message):
    MESSAGES.append(message)


def pump(app, ms):
    end = time.monotonic() + ms / 1000.0
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.008)


def load_rig(app, **props):
    view = QQuickView()
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    view.setSource(QUrl.fromLocalFile(str(BASE / "contents/ui/MisoRig.qml")))
    if view.status() == QQuickView.Status.Error:
        for error in view.errors():
            print("QML ERROR:", error.toString(), file=sys.stderr)
        return None
    root = view.rootObject()
    for key, value in props.items():
        root.setProperty(key, value)
    view.resize(260, 234)
    view.show()
    pump(app, 120)
    return view, root


def pixels(view):
    img = view.grabWindow()
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return hashlib.sha256(bytes(buf.data())).hexdigest()


def main():
    QGuiApplication.setOrganizationName("TheSummerTriangle.Test")
    QGuiApplication.setApplicationName("MisoAnimTest")
    os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="miso-anim-")
    qInstallMessageHandler(handler)
    app = QGuiApplication(sys.argv)

    # 1. Breathing is visible: idle frames while animated are all distinct.
    view, root = load_rig(app, pose="rest", face="idle", animated=True)
    assert view is not None, "rig failed to load"
    hashes = {pixels(view)}
    for _ in range(4):
        pump(app, 420)
        hashes.add(pixels(view))
    assert len(hashes) >= 3, "animated idle produced static frames"
    breath_mid = float(root.property("breath"))
    assert 0 <= breath_mid <= 1.6, "breath stays in its awake range"
    print("PASS: idle breathing visibly animates (%d distinct frames in ~1.7 s)" % len(hashes))

    # 2. Pose changes blend instead of snapping.
    assert abs(float(root.property("bodyDrop"))) < 1e-6, "rest starts at neutral drop"
    root.setProperty("pose", "curl")
    pump(app, 140)
    mid = float(root.property("bodyDrop"))
    assert 1.0 < mid < 11.0, "curl settles gradually (mid-blend was %.2f)" % mid
    pump(app, 750)
    settled = float(root.property("bodyDrop"))
    assert settled > 12.0, "curl fully settles (%.2f)" % settled
    print("PASS: pose transitions blend (%.1f px through the 420 ms easing)" % mid)

    # 3. Gait clock only runs while animated; walking drives phase.
    root.setProperty("pose", "rest")
    pump(app, 500)
    root.setProperty("moving", True)
    phase_samples = []
    for _ in range(3):
        pump(app, 180)
        phase_samples.append(float(root.property("phase")))
    assert len(set(phase_samples)) >= 2, "walk phase does not advance"
    assert all(0.0 <= p <= 1.0 for p in phase_samples), "phase stays in [0,1]"
    print("PASS: walking drives the gait clock (phase samples %s)" %
          [round(p, 2) for p in phase_samples])

    # 4. Reduced motion is pixel-frozen: no breath, no wag, identical frames.
    view2, root2 = load_rig(app, pose="rest", face="idle", animated=False)
    assert view2 is not None
    root2.setProperty("moving", True)
    pump(app, 600)
    assert float(root2.property("phase")) == 0.0, "phase must not run when reduced"
    assert float(root2.property("breath")) == 0.0, "breath must rest when reduced"
    assert float(root2.property("wag")) == 0.0, "wag must rest when reduced"
    frozen = {pixels(view2)}
    for _ in range(3):
        pump(app, 400)
        frozen.add(pixels(view2))
    assert len(frozen) == 1, "reduced motion is not pixel-frozen"
    print("PASS: reduced motion renders a completely still rig")

    # 5. The sleep twitch machinery runs without QML errors when curled.
    view3, root3 = load_rig(app, pose="curl", face="sleep", animated=True)
    assert view3 is not None
    twitch_seen = False
    for _ in range(60):
        pump(app, 250)
        if abs(float(root3.property("earTwitch"))) > 0 or root3.property("pendingFlicks"):
            twitch_seen = True
            break
    assert twitch_seen, "no sleep twitch fired within 12 s of curling up"
    print("PASS: sleeping rig fires an ear twitch within its budget")

    # 6. v0.9.4 day-in-the-life poses load, blend, and drive their own terms.
    view4, root4 = load_rig(app, pose="groom", face="content", animated=True)
    assert view4 is not None, "groom rig failed to load"
    pump(app, 250)
    assert float(root4.property("phase")) > 0.0, "grooming runs its wash cycle"
    lick_samples = []
    for _ in range(12):
        pump(app, 110)
        lick_samples.append(float(root4.property("lick")))
    assert any(v > 0.1 for v in lick_samples), "grooming dips for a lick"
    assert float(root4.property("pawLift")) > 18.0, "grooming paw rises"
    assert float(root4.property("pawLean")) > 6.0, "grooming paw reaches"
    print("PASS: grooming pose blends and drives paw/lick terms")

    view5, root5 = load_rig(app, pose="crouch", face="curious", animated=True)
    assert view5 is not None, "crouch rig failed to load"
    pump(app, 500)
    assert float(root5.property("bodyDrop")) > 2.0, "crouch lowers the body"
    wiggle_samples = []
    for _ in range(8):
        pump(app, 110)
        wiggle_samples.append(float(root5.property("wiggle")))
    assert any(abs(w) > 0.1 for w in wiggle_samples), "crouch wiggle fires before the pounce"
    print("PASS: crouch pose blends and drives the pre-pounce wiggle")

    for pose, face in (("loaf", "sleepy"), ("side", "sleepy")):
        view6, root6 = load_rig(app, pose=pose, face=face, animated=True)
        assert view6 is not None, f"{pose} rig failed to load"
        pump(app, 500)
        assert float(root6.property("bodyDrop")) > 5.0, f"{pose} lowers the body"
        assert float(root6.property("tuck")) != 0.0, f"{pose} adjusts the paws"

    bad = [m for m in MESSAGES
           if any(token in m for token in ("ReferenceError", "TypeError", "SyntaxError",
                                           "is not defined", "Cannot assign to non-existent",
                                           "Unable to assign"))]
    if bad:
        print("QML binding errors:", file=sys.stderr)
        for m in bad:
            print("  " + m, file=sys.stderr)
        return 1

    print("PASS: rig animation test completed without QML errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
