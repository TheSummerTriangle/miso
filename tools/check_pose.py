#!/usr/bin/env python3
"""Dev-only artwork validator for Miso (headless, no image viewing needed).

Renders every master pose and rig layer with Qt's own SVG engine and checks:
  * every SVG parses and renders non-empty through QtSvg (same engine as QML),
  * nothing paints outside the 160x144 canvas (clipping guard),
  * key anatomical sample points carry the expected colors,
  * the silhouette bounding box stays inside the designed envelope,
  * no unsupported SVG features (filters, masks, gradients) sneak in.

Exit code 0 = all checks pass. Intended for use after tools/build_rig.py.
"""
import sys
import tempfile
from pathlib import Path

from PyQt6.QtCore import Qt, QByteArray
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / 'contents' / 'images'
RIG = IMAGES / 'rig'
SCALE = 4
W, H = 160, 144

BANNED = ('<filter', '<mask', 'linearGradient', 'radialGradient', 'clipPath',
          '<style', 'class=', 'animate', '<script', 'href=', 'xlink:')

FACE_SET = ('idle', 'blink', 'curious', 'happy', 'sleep', 'left', 'right',
            'content', 'playful', 'sleepy', 'affectionate', 'surprised', 'annoyed')
LAYERS = ('shadow', 'tail', 'torso', 'paw-left', 'paw-right',
          'ear-left', 'ear-right', 'scarf', 'scarf-tip')


def render(path):
    data = path.read_bytes()
    r = QSvgRenderer(QByteArray(data))
    if not r.isValid():
        return None
    img = QImage(W * SCALE, H * SCALE, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r.render(p)
    p.end()
    return img


def pixel(img, x, y):
    return img.pixelColor(int(x * SCALE), int(y * SCALE))


def close(c, want, fuzz=46):
    want = QColor(want)
    return (abs(c.red() - want.red()) <= fuzz
            and abs(c.green() - want.green()) <= fuzz
            and abs(c.blue() - want.blue()) <= fuzz
            and c.alpha() > 40)


def bounds_ok(img, x0=20, y0=10, x1=154, y1=142):
    """No painted pixel may lie outside the designed envelope."""
    bad = []
    for py in range(img.height()):
        for px in range(img.width()):
            if img.pixelColor(px, py).alpha() > 24:
                x, y = px / SCALE, py / SCALE
                if x < x0 or x > x1 or y < y0 or y > y1:
                    bad.append((round(x, 1), round(y, 1)))
                    if len(bad) > 8:
                        return bad
    return bad


# (x, y, color, description) sampled from every whole-character pose
BODY_SAMPLES = [
    (72, 45, '#45475a', 'forehead fur'),
    (72, 58, '#f5e0dc', 'brow marking'),
    (68, 72, '#f5e0dc', 'muzzle marking'),
    (72, 74.5, '#b58391', 'nose'),
    (73, 100, '#94e2d5', 'scarf band'),
    (103, 109, '#94e2d5', 'scarf tip'),
    (57, 118.5, '#f5e0dc', 'left paw'),
    (90, 118.5, '#f5e0dc', 'right paw'),
    (74, 112, '#f5e0dc', 'chest bib'),
    (77, 127, '#11111b', 'ground shadow'),
    (140, 84, '#45475a', 'tail'),
    (36, 30, '#45475a', 'left ear outer'),
    (43, 33, '#eba0ac', 'left ear inner'),
    (108, 30, '#45475a', 'right ear outer'),
]

# eyes differ per face (samples encode the default 'cozy' style geometry:
# ring rx4.6/ry4.9 at (56,64), fuller round pupil centered (56,64.5))
EYE_SAMPLES = {
    'idle': [(56, 64.5, '#1b1c28', 'left pupil'), (88, 64.5, '#1b1c28', 'right pupil'),
             (54.4, 61.5, '#fff8ef', 'left highlight')],
    'left': [(53.4, 64.5, '#1b1c28', 'left pupil shifted'), (85.4, 64.5, '#1b1c28', 'right pupil shifted')],
    'right': [(58.6, 64.5, '#1b1c28', 'left pupil shifted'), (90.6, 64.5, '#1b1c28', 'right pupil shifted')],
    'blink': [(56, 66.6, '#2a2b3a', 'closed left lid'), (88, 66.6, '#2a2b3a', 'closed right lid')],
    'sleep': [(56, 66.6, '#2a2b3a', 'sleeping left lid'), (88, 66.6, '#2a2b3a', 'sleeping right lid')],
    'happy': [(56, 63, '#2a2b3a', 'happy left arc'), (88, 63, '#2a2b3a', 'happy right arc')],
    'curious': [(72, 79, '#4b4e63', 'open mouth'), (72, 82, '#eba0ac', 'tongue')],
    'content': [(53, 60.3, '#f5e0dc', 'content lid covers upper iris'),
                (56, 63, '#1b1c28', 'content pupil still visible'),
                (72, 80.2, '#4b4e63', 'content smile')],
    'playful': [(56, 62.5, '#2a2b3a', 'playful wink arc'),
                (88, 65, '#1b1c28', 'playful open pupil'),
                (72, 80.2, '#4b4e63', 'playful grin')],
    'sleepy': [(56, 61, '#f5e0dc', 'sleepy lid mostly closed'),
               (56, 68, '#fab387', 'sleepy iris sliver'),
               (72, 80, '#4b4e63', 'sleepy small mouth')],
    'affectionate': [(56, 63, '#2a2b3a', 'affectionate left arc'),
                     (88, 63, '#2a2b3a', 'affectionate right arc'),
                     (69, 80.8, '#4b4e63', 'affectionate smile')],
    'surprised': [(56, 64.5, '#1b1c28', 'surprised small round pupil'),
                  (51.5, 64.5, '#fab387', 'surprised wide iris'),
                  (72, 77.8, '#4b4e63', 'surprised open mouth')],
    'annoyed': [(59, 63, '#fab387', 'annoyed narrowed eye still open'),
                (56, 65, '#1b1c28', 'annoyed pupil'),
                (72, 79.4, '#4b4e63', 'annoyed flat frown')],
}

# Expression variants generated from the same eye geometry: half-lid stages
# must actually cover the upper eye, gaze copies must actually shift pupils.
HALF_ANATOMY = (56, 58.6, '#f5e0dc', 'half-lid covers the upper eye')
VARIANT_SAMPLES = {
    'idle-glL': [(52.4, 64.5, '#1b1c28', 'gaze-left pupil')],
    'idle-glR': [(59.6, 64.5, '#1b1c28', 'gaze-right pupil')],
    'curious-glL': [(52.4, 64.5, '#1b1c28', 'curious gaze-left pupil')],
    'curious-glR': [(59.6, 64.5, '#1b1c28', 'curious gaze-right pupil')],
    'content-glL': [(52.4, 64.5, '#1b1c28', 'content gaze-left pupil')],
    'content-glR': [(59.6, 64.5, '#1b1c28', 'content gaze-right pupil')],
    'surprised-glL': [(52.4, 64.5, '#1b1c28', 'surprised gaze-left pupil')],
    'surprised-glR': [(59.6, 64.5, '#1b1c28', 'surprised gaze-right pupil')],
    'annoyed-glL': [(52.4, 64.5, '#1b1c28', 'annoyed gaze-left pupil')],
    'annoyed-glR': [(59.6, 64.5, '#1b1c28', 'annoyed gaze-right pupil')],
    'playful-glL': [(84.4, 64.5, '#1b1c28', 'playful gaze-left pupil')],
    'playful-glR': [(91.6, 64.5, '#1b1c28', 'playful gaze-right pupil')],
}


def styles_ok(fails):
    """The visual style switch must really retune the eyes. The shipped rig
    above is built with build_rig.DEFAULT_STYLE; here each style's head-idle
    is generated and rendered in memory to prove the switch is not a no-op:
    the v0.9-era, cozy and modern irises are amber at that point, the classic
    recovery (original single dark almond eye) is fur-ink, and classic draws
    no lid line or lashes at rest."""
    import build_rig as br
    for st, want in (('current', '#fab387'), ('cozy', '#fab387'),
                     ('modern', '#fab387'), ('classic', '#313244')):
        br.set_style(st)
        frags = br.head_layer('idle')
        if st == 'classic' and any(br.LID in f for f in frags):
            fails.append(f'style classic: rest face should draw no lid/lash ink')
        tmp = Path(tempfile.mkstemp(suffix='.svg')[1])
        tmp.write_text(br.svg_doc(frags), encoding='utf-8')
        img = render(tmp)
        tmp.unlink()
        if img is None:
            fails.append(f'style {st}: head-idle did not render')
            continue
        c = pixel(img, 52.5, 62)
        if not close(c, want):
            fails.append(f'style {st}: iris at (52.5,62) is '
                         f'#{c.red():02x}{c.green():02x}{c.blue():02x}, want {want}')
    br.set_style(br.DEFAULT_STYLE)


def main():
    fails = []
    faces = list(FACE_SET)
    pose_files = faces + [f'{d}-step{n}' for d in ('left', 'right') for n in (1, 2)]
    for name in pose_files:
        path = IMAGES / (name + '.svg')
        text = path.read_text(encoding='utf-8')
        for token in BANNED:
            if token in text:
                fails.append(f'{name}: unsupported SVG feature {token!r}')
        img = render(path)
        if img is None:
            fails.append(f'{name}: QtSvg could not render')
            continue
        face = name if name in EYE_SAMPLES else name.split('-')[0]
        samples = BODY_SAMPLES + EYE_SAMPLES.get(face, [])
        for x, y, want, label in samples:
            if not close(pixel(img, x, y), want):
                c = pixel(img, x, y)
                fails.append(f'{name}: {label} at ({x},{y}) is #{c.red():02x}{c.green():02x}{c.blue():02x} a{c.alpha()}, want {want}')
        bad = bounds_ok(img)
        if bad:
            fails.append(f'{name}: paints outside envelope at {bad}')
    for name in LAYERS:
        img = render(RIG / (name + '.svg'))
        if img is None:
            fails.append(f'rig/{name}: QtSvg could not render')
            continue
        painted = sum(1 for py in range(0, img.height(), 4)
                      for px in range(0, img.width(), 4)
                      if img.pixelColor(px, py).alpha() > 8)
        if painted == 0:
            fails.append(f'rig/{name}: layer paints nothing')
    # The ear layers carry their own motion now, so they must be registered
    # on the canvas at the master pose anatomy points, not just non-empty.
    for layer, samples in (('ear-left', [(36, 30, '#45475a'), (43, 33, '#eba0ac')]),
                           ('ear-right', [(108, 30, '#45475a'), (101, 33, '#eba0ac')])):
        img = render(RIG / (layer + '.svg'))
        if img is None:
            continue
        for x, y, want in samples:
            if not close(pixel(img, x, y), want):
                c = pixel(img, x, y)
                fails.append(f'rig/{layer}: anatomy at ({x},{y}) is '
                             f'#{c.red():02x}{c.green():02x}{c.blue():02x}, want {want}')
    for f in faces:
        if render(RIG / f'head-{f}.svg') is None:
            fails.append(f'rig/head-{f}: QtSvg could not render')
    # Expression variants: every generated head layer must render, half-lid
    # stages must cover the upper eye, and gaze copies must shift the pupils.
    head_files = sorted(p.name[5:-4] for p in RIG.glob('head-*.svg'))
    for name in head_files:
        img = render(RIG / f'head-{name}.svg')
        if img is None:
            fails.append(f'rig/head-{name}: QtSvg could not render')
            continue
        if name.endswith('-half'):
            if not close(pixel(img, *HALF_ANATOMY[:2]), HALF_ANATOMY[2]):
                c = pixel(img, *HALF_ANATOMY[:2])
                fails.append(f'rig/head-{name}: {HALF_ANATOMY[3]} failed at '
                             f'({HALF_ANATOMY[0]},{HALF_ANATOMY[1]}) is #{c.red():02x}{c.green():02x}{c.blue():02x}')
        for x, y, want, label in VARIANT_SAMPLES.get(name, []):
            if not close(pixel(img, x, y), want):
                c = pixel(img, x, y)
                fails.append(f'rig/head-{name}: {label} at ({x},{y}) is '
                             f'#{c.red():02x}{c.green():02x}{c.blue():02x}, want {want}')
    # Variants must be visually distinct from their base face (a silent
    # generator argument bug would otherwise pass every point sample).
    for name in head_files:
        if name.split('-')[0] in ('idle', 'curious', 'content', 'playful',
                                  'sleepy', 'surprised', 'annoyed') and name != name.split('-')[0]:
            base = render(RIG / ('head-' + name.split('-')[0] + '.svg'))
            var = render(RIG / ('head-' + name + '.svg'))
            if base is not None and var is not None:
                same = all(base.pixelColor(px, py) == var.pixelColor(px, py)
                           for py in range(0, base.height(), 7)
                           for px in range(0, base.width(), 7))
                if same:
                    fails.append(f'rig/head-{name}: identical to its base face')
    # Props share the single-source flat-fill aesthetic and Qt's SVG subset;
    # every prop (including the v0.9.4 lifestyle props) must parse, paint,
    # stay inside its own canvas and avoid banned features.
    props = sorted(IMAGES.glob('prop-*.svg'))
    assert len(props) >= 13, f'prop inventory unexpectedly small: {len(props)}'
    for path in props:
        text = path.read_text(encoding='utf-8')
        for token in BANNED:
            if token in text:
                fails.append(f'{path.name}: unsupported SVG feature {token!r}')
        img = render(path)
        if img is None:
            fails.append(f'{path.name}: QtSvg could not render')
            continue
        painted = sum(1 for py in range(0, img.height(), 4)
                      for px in range(0, img.width(), 4)
                      if img.pixelColor(px, py).alpha() > 8)
        if painted == 0:
            fails.append(f'{path.name}: prop paints nothing')
    styles_ok(fails)
    import build_rig as br
    if fails:
        print('ARTWORK CHECK FAILURES:')
        for m in fails:
            print('  -', m)
        return 1
    print(f'PASS: {len(pose_files)} poses + {len(LAYERS) + len(faces)} rig layers render through QtSvg '
          f'with expected anatomy and clean canvas bounds (visual style: '
          f'{br.DEFAULT_STYLE}); all four styles generate')
    return 0


if __name__ == '__main__':
    sys.exit(main())
