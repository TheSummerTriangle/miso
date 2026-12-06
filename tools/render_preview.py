#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Dev-only rig pose renderer for Miso (QtSvg, no QML scene needed).

Composites the rig layers from contents/images/rig/ using the exact static
transform table from tools/pose_frames.py (which mirrors MisoRig.qml), then:
  * renders each pose to previews/rig-<pose>.png at 3x,
  * builds previews/pose-sheet.png showing all poses side by side,
  * checks every composite stays inside the 160x144 canvas and paints,
  * cross-checks the idle composite against the idle master pose at the
    anatomy sample points, proving rig layer registration is intact.

Run after tools/build_rig.py. Exit 0 = all checks pass.
"""
import sys
from pathlib import Path

try:
    from PyQt6.QtCore import QByteArray, QRectF
    from PyQt6.QtGui import QColor, QImage, QPainter, QTransform
    from PyQt6.QtSvg import QSvgRenderer
except ImportError:
    from PySide6.QtCore import QByteArray, QRectF, QTransform
    from PyQt6.QtGui import QColor, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pose_frames import FRAMES, LAYER_ORDER

ROOT = Path(__file__).resolve().parents[1]
RIG = ROOT / 'contents' / 'images' / 'rig'
IMAGES = ROOT / 'contents' / 'images'
PREVIEWS = ROOT / 'previews'
W, H = 160, 144

BODY_SAMPLES = [
    (72, 45, '#45475a'), (72, 58, '#f5e0dc'), (68, 72, '#f5e0dc'),
    (72, 74.5, '#b58391'), (73, 100, '#94e2d5'), (103, 109, '#94e2d5'),
    (57, 118.5, '#f5e0dc'), (90, 118.5, '#f5e0dc'), (74, 112, '#f5e0dc'),
    (77, 127, '#11111b'), (140, 84, '#45475a'), (36, 30, '#45475a'),
    (43, 33, '#eba0ac'), (108, 30, '#45475a'), (56, 64.5, '#1b1c28'),
]


def op_transform(t, op):
    # Qt (row vectors) applies the most recently called transform to points
    # first, so pivot ops are written with the inverse-shift call order.
    kind = op[0]
    if kind == 'translate':
        t.translate(op[1], op[2])
    elif kind == 'rotate':
        _, deg, ox, oy = op
        t.translate(ox, oy)
        t.rotate(deg)
        t.translate(-ox, -oy)
    elif kind == 'scale':
        _, sx, sy, ox, oy = op
        t.translate(ox, oy)
        t.scale(sx, sy)
        t.translate(-ox, -oy)
    else:
        raise ValueError(f'unknown op {op!r}')
    return t


def layer_ops(frame, layer):
    head = frame['head']
    if layer == 'shadow':
        return []
    if layer == 'tail':
        return frame['tail']
    if layer == 'torso':
        return frame['torso']
    if layer == 'paw-left':
        return frame['pawL']
    if layer == 'paw-right':
        return frame['pawR']
    if layer == 'ear-left':
        return head + frame['earL']
    if layer == 'ear-right':
        return head + frame['earR']
    if layer == 'head':
        return head
    if layer == 'scarf-tip':
        return head + frame['tip_extra']
    if layer == 'scarf':
        return head
    raise KeyError(layer)


def layer_source(frame, layer):
    if layer == 'head':
        return RIG / f"head-{frame['face']}.svg"
    return RIG / f'{layer}.svg'


def render_frame(frame, scale):
    img = QImage(W * scale, H * scale, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for layer in LAYER_ORDER:
        ops = layer_ops(frame, layer)
        m = QTransform()
        # Qt applies transforms to points in reverse call order (row vectors),
        # so accumulate outer-to-inner: scale first (outermost), then the QML
        # transform list reversed (QML lists innermost first).
        m.scale(scale, scale)
        for op in reversed(ops):
            op_transform(m, op)
        p.setTransform(m, False)
        renderer = QSvgRenderer(QByteArray(layer_source(frame, layer).read_bytes()))
        if not renderer.isValid():
            raise RuntimeError(f'QtSvg failed to load {layer_source(frame, layer)}')
        renderer.render(p, QRectF(0, 0, W, H))
    p.end()
    return img


def img_bounds(img, scale, alpha_min=24):
    minx, miny, maxx, maxy = 1e9, 1e9, -1e9, -1e9
    painted = 0
    for py in range(0, img.height(), 2):
        for px in range(0, img.width(), 2):
            if img.pixelColor(px, py).alpha() > alpha_min:
                painted += 1
                minx, maxx = min(minx, px), max(maxx, px)
                miny, maxy = min(miny, py), max(maxy, py)
    return painted, (minx / scale, miny / scale, maxx / scale, maxy / scale)


def close(c, want, fuzz=60):
    w = QColor(want)
    return (abs(c.red() - w.red()) <= fuzz and abs(c.green() - w.green()) <= fuzz
            and abs(c.blue() - w.blue()) <= fuzz and c.alpha() > 40)


def main():
    PREVIEWS.mkdir(exist_ok=True)
    fails = []
    sheets = []
    for frame in FRAMES:
        slug = frame['name'].lower()
        img = render_frame(frame, 3)
        img.save(str(PREVIEWS / f'rig-{slug}.png'))
        painted, (x0, y0, x1, y1) = img_bounds(img, 3)
        if painted == 0:
            fails.append(f'{frame["name"]}: composite paints nothing')
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            fails.append(f'{frame["name"]}: paints outside canvas at {(x0, y0, x1, y1)}')
        if frame['name'] == 'Idle':
            master = QSvgRenderer(QByteArray((IMAGES / 'idle.svg').read_bytes()))
            ref = QImage(W * 3, H * 3, QImage.Format.Format_ARGB32)
            ref.fill(QColor(0, 0, 0, 0))
            q = QPainter(ref)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            master.render(q)
            q.end()
            for x, y, want in BODY_SAMPLES:
                got, exp = img.pixelColor(int(x * 3), int(y * 3)), ref.pixelColor(int(x * 3), int(y * 3))
                if not close(got, want) or not close(exp, want):
                    fails.append(f'Idle composite vs master mismatch at ({x},{y}): '
                                 f'rig #{got.red():02x}{got.green():02x}{got.blue():02x} '
                                 f'master #{exp.red():02x}{exp.green():02x}{exp.blue():02x}')
        sheets.append(img)

    pad = 12
    cell_w = max(im.width() for im in sheets) + pad
    sheet = QImage(cell_w * len(sheets), H * 3 + 2 * pad, QImage.Format.Format_ARGB32)
    sheet.fill(QColor(30, 30, 46, 255))
    q = QPainter(sheet)
    for i, im in enumerate(sheets):
        q.drawImage(i * cell_w + pad // 2, pad, im)
    q.end()
    sheet.save(str(PREVIEWS / 'pose-sheet.png'))

    if fails:
        print('RIG PREVIEW FAILURES:')
        for m in fails:
            print('  -', m)
        return 1
    print(f'PASS: {len(FRAMES)} rig pose composites rendered; bounds clean; '
          f'idle composite matches master anatomy samples')
    print('previews written:', ', '.join(p.name for p in sorted(PREVIEWS.glob('*.png'))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
