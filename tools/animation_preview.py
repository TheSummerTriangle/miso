#!/usr/bin/env python3
"""Dev-only animated rig preview (never shipped, never asserted on).

Drives the real MisoRig.qml through a choreographed timeline offscreen,
grabs ~25 fps of frames into previews/animation/ and writes a small
self-contained HTML player at previews/animation.html. If ffmpeg is
available the frame set is also encoded to previews/animation.webm.

Run with QT_QPA_PLATFORM=offscreen.
"""
import os
import shutil
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "previews" / "animation"
HTML = BASE / "previews" / "animation.html"
FPS = 25

# (label, seconds, property dict applied when the segment starts)
TIMELINE = [
    ("idle", 3.2, {"pose": "rest", "face": "idle", "moving": False,
                   "petting": False, "animated": True}),
    ("walk right", 3.2, {"pose": "rest", "moving": True, "direction": 1}),
    ("turn and walk left", 2.4, {"direction": -1}),
    ("hop", 2.6, {"pose": "hop", "moving": False, "face": "happy",
                  "direction": 1}),
    ("dance", 3.4, {"pose": "dance", "face": "happy"}),
    ("settle to sitting", 2.4, {"pose": "sit", "face": "curious"}),
    ("curl up and sleep", 5.2, {"pose": "curl", "face": "sleep"}),
    ("petting while curled", 2.6, {"petting": True, "face": "happy"}),
    ("wake and settle", 2.6, {"pose": "rest", "face": "idle", "petting": False}),
]


def main():
    app = QGuiApplication(sys.argv)
    view = QQuickView()
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    view.setSource(QUrl.fromLocalFile(str(BASE / "contents" / "ui" / "MisoRig.qml")))
    if view.status() == QQuickView.Status.Error:
        for error in view.errors():
            print("QML ERROR:", error.toString(), file=sys.stderr)
        return 1
    root = view.rootObject()
    view.resize(320, 288)
    view.show()

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    frames = []
    index = 0
    for label, seconds, props in TIMELINE:
        start = index
        for key, value in props.items():
            root.setProperty(key, value)
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            app.processEvents()
            frame = OUT / ("%04d.png" % index)
            view.grabWindow().save(str(frame), "PNG")
            frames.append((label, index))
            index += 1
            time.sleep(1.0 / FPS - 0.004)
        print("segment: %s (%d frames)" % (label, index - start))

    names = sorted(p.name for p in OUT.glob("*.png"))

    labels = {}
    for label, i in frames:
        labels[i] = label
    timeline_json = ",".join('"%s"' % names[i] for i in range(len(names)))
    label_json = ",".join('"%s"' % labels[i] for i in range(len(names)))
    HTML.write_text("""<!doctype html>
<meta charset="utf-8"><title>Miso rig animation preview (dev)</title>
<style>
body{background:#11111b;color:#cdd6f4;font-family:sans-serif;margin:24px}
img{image-rendering:pixelated;background:#181825;border-radius:8px}
#bar{display:flex;gap:8px;align-items:center;margin:12px 0}
input[type=range]{flex:1}
code{color:#a6e3a1}
</style>
<h1>Miso rig animation preview <code>dev-only</code></h1>
<img id="f" src="%s" width="320" height="288">
<div id="bar">
<button id="play">pause</button>
<input id="scrub" type="range" min="0" max="%d" value="0">
<span id="t"></span>
</div>
<p>Timeline: %s</p>
<script>
const frames=[%s]; const labels=[%s];
let i=0, playing=true;
const img=document.getElementById('f'), scrub=document.getElementById('scrub'),
      t=document.getElementById('t'), play=document.getElementById('play');
function show(){img.src='%s/'+frames[i];scrub.value=i;t.textContent=i+' · '+labels[i];}
setInterval(()=>{if(playing){i=(i+1)%%frames.length;show();}},%d);
scrub.oninput=()=>{i=+scrub.value;show();};
play.onclick=()=>{playing=!playing;play.textContent=playing?'pause':'play';};
show();
</script>
""" % (names[0], len(names) - 1,
       " → ".join(l for l, _, _ in TIMELINE),
       timeline_json, label_json, OUT.name, int(1000 / FPS)))

    webm = BASE / "previews" / "animation.webm"
    if shutil.which("ffmpeg"):
        attempts = [
            'ffmpeg -v error -y -framerate %d -i "%s/%%04d.png" '
            '-c:v libvpx-vp9 -pix_fmt yuva420p -auto-alt-ref 0 "%s"',
            'ffmpeg -v error -y -framerate %d -i "%s/%%04d.png" '
            '-vf format=rgb24 -c:v libvpx -pix_fmt yuv420p "%s"',
        ]
        for cmd in attempts:
            if os.system(cmd % (FPS, OUT, webm)) == 0:
                print("encoded %s" % webm)
                break
        else:
            webm.unlink(missing_ok=True)
            print("ffmpeg encoding skipped (encoder unavailable)")
    print("PASS: %d frames -> %s and %s" % (len(names), OUT, HTML))
    return 0


if __name__ == "__main__":
    sys.exit(main())
