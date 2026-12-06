#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Dev-only activity gallery for Miso.

Reads the activity stories straight from contents/ui/Life.js (through Node),
renders each beat as a small rig + prop composite using the same pose mirror
as render_preview.py, and writes previews/activity-gallery.html.

This is an inspection aid: it does not change runtime code, install Miso, or
introduce external dependencies beyond QtSvg + Node for preview generation.
"""
import html
import json
import subprocess
import sys
from pathlib import Path

try:
    from PyQt6.QtCore import QByteArray, QRectF
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtSvg import QSvgRenderer
except ImportError:
    from PySide6.QtCore import QByteArray, QRectF
    from PyQt6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pose_frames import frame
from render_preview import W, H, img_bounds, render_frame

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "contents" / "images"
PREVIEWS = ROOT / "previews"
ACTIVITY_DIR = PREVIEWS / "activities"
DUMP_JS = r"""
const fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const root = process.cwd();
const ctx = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root, 'contents/ui/Life.js'), 'utf8'), ctx);
const stories = ctx.events.map(e => ({
  id: e.id, title: e.title, kind: e.kind,
  beats: ctx.story(e.id, () => 0).map(b => ({
    title: b.title, face: b.face, prop: b.prop || '', action: b.action, seconds: b.seconds
  }))
}));
process.stdout.write(JSON.stringify(stories));
"""

# Rough, hand-tuned prop rectangles in the 160x144 rig canvas. The gallery is
# for reviewing staging; these are not used by the runtime.
PROP_RECTS = {
    "fish": (100, 100, 40),
    "box": (68, 88, 56),
    "read": (84, 92, 48),
    "tea": (98, 104, 40),
    "butterfly": (118, 58, 36),
    "headphones": (58, 28, 44),
    "visitor": (106, 98, 44),
    "yarn": (104, 106, 26),
    "toy": (74, 94, 48),
    "telescope": (102, 82, 48),
    "easel": (90, 94, 48),
    "plant": (100, 98, 42),
    "can": (104, 108, 34),
}


def dump_activities():
    node = subprocess.run(
        ["node", "-e", DUMP_JS],
        capture_output=True,
        text=True,
        check=True,
        cwd=str(ROOT),
    )
    return json.loads(node.stdout)


def beat_frame(action, face):
    action = action or "rest"
    wag = 2
    if action == "walk":
        f = frame("beat", "walk", face, phase=0.25, walk=True, wag=5)
    elif action == "hop":
        f = frame("beat", "hop", face, phase=0.47, hop=True, wag=9)
    elif action == "dance":
        f = frame("beat", "dance", face, phase=0.375, dance=True, wag=4)
    elif action == "groom":
        f = frame("beat", "groom", face, phase=0.22, groom=True, wag=3)
    elif action == "crouch":
        f = frame("beat", "crouch", face, phase=0.4, crouch=True, wag=-3)
    elif action == "stretch":
        f = frame("beat", "stretch", face, wag=2)
    elif action == "curl":
        f = frame("beat", "curl", face, breath=1.4)
    elif action == "loaf":
        f = frame("beat", "loaf", face, breath=1.2, wag=0)
    elif action == "side":
        f = frame("beat", "side", face, breath=1.4, wag=0)
    elif action in ("sit", "peek"):
        f = frame("beat", "sit", face, wag=3)
    else:
        f = frame("beat", "rest", face, wag=2)
    f["face"] = face
    return f


def draw_prop(img, prop, scale=2):
    if not prop or prop not in PROP_RECTS:
        return True
    x, y, size = PROP_RECTS[prop]
    if x < 0 or y < 0 or x + size > W or y + size > H:
        return False
    path = IMAGES / f"prop-{prop}.svg"
    if not path.exists():
        return False
    renderer = QSvgRenderer(QByteArray(path.read_bytes()))
    if not renderer.isValid():
        return False
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(p, QRectF(x * scale, y * scale, size * scale, size * scale))
    p.end()
    return True


def render_beat(activity_id, index, beat):
    f = beat_frame(beat["action"], beat["face"])
    img = render_frame(f, 2)
    if not draw_prop(img, beat["prop"], 2):
        raise RuntimeError(f"cannot stage {activity_id} beat {index} prop {beat['prop']!r}")
    painted, bounds = img_bounds(img, 2)
    if painted == 0:
        raise RuntimeError(f"{activity_id} beat {index} paints nothing")
    return img, bounds


def slug(s):
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in s.lower()).strip("-")


def main():
    PREVIEWS.mkdir(exist_ok=True)
    ACTIVITY_DIR.mkdir(exist_ok=True)
    for old in ACTIVITY_DIR.glob("*.png"):
        old.unlink()

    activities = dump_activities()
    cells = []
    for event in activities:
        beats_html = []
        for i, beat in enumerate(event["beats"]):
            img, bounds = render_beat(event["id"], i, beat)
            name = f"{slug(event['id'])}-{i:02d}.png"
            out = ACTIVITY_DIR / name
            img.save(str(out))
            x0, y0, x1, y1 = bounds
            prop = f" · {beat['prop']}" if beat["prop"] else ""
            beats_html.append(
                "<figure>"
                f"<img loading=\"lazy\" src=\"activities/{html.escape(name)}\" alt=\"{html.escape(beat['title'])}\">"
                f"<figcaption>{html.escape(beat['title'])}<br>"
                f"<small>{beat['action']}{prop} · {beat['seconds']}s · bounds "
                f"{x0:.0f},{y0:.0f} to {x1:.0f},{y1:.0f}</small></figcaption>"
                "</figure>"
            )
        cells.append(
            "<section>"
            f"<h2>{html.escape(event['title'])}</h2>"
            f"<p><code>{html.escape(event['id'])}</code> · {html.escape(event['kind'])} · {len(event['beats'])} beats</p>"
            f"<div class=\"beats\">{''.join(beats_html)}</div>"
            "</section>"
        )

    html_text = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Miso Activity Gallery</title>
<style>
:root { color-scheme: dark; background:#11111b; color:#cdd6f4; font-family:sans-serif; }
h1 { color:#f5e0dc; margin:0; }
.sub { color:#a6adc8; margin-bottom:1.5rem; }
section { border:1px solid #313244; border-radius:10px; padding:1rem; margin-bottom:1rem; background:#181825; }
h2 { color:#89b4fa; margin:0 0 .25rem; font-size:1.05rem; }
section p { color:#a6adc8; margin:.25rem 0 .75rem; font-size:.85rem; }
.beats { display:flex; gap:.75rem; overflow-x:auto; }
figure { margin:0; text-align:center; }
img { width:160px; height:144px; background:#1e1e2e; border-radius:8px; border:1px solid #313244; image-rendering:auto; }
figcaption { font-size:.75rem; max-width:180px; margin-top:.35rem; }
small { color:#9399b2; }
</style>
</head>
<body>
<h1>Miso Activity Gallery</h1>
<div class="sub">Generated from <code>Life.js</code> with deterministic first random values. Dev-only, not shipped as runtime UI.</div>
""" + "\n".join(cells) + """
</body>
</html>
"""
    (PREVIEWS / "activity-gallery.html").write_text(html_text, encoding="utf-8")
    print(f"PASS: {len(activities)} activities, {sum(len(a['beats']) for a in activities)} beat previews")
    print(f"gallery: {PREVIEWS / 'activity-gallery.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
