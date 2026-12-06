#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Dev-only expression gallery for Miso v0.9.2.

Renders every expression face on the full idle rig (same static transform
table as tools/pose_frames.py / render_preview.py, with the expression ear
posture and gaze tilt mirrored from Motion.js), then writes
previews/expression-gallery.html: labelled cards for all eight expressions,
the slow-blink stages, gaze variants, and small CSS-animated demos of the
restrained behaviours (slow blink, glance, and the blink-anchored swap).

Run after tools/build_rig.py. Exit 0 = gallery built.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pose_frames import frame
from render_preview import render_frame

ROOT = Path(__file__).resolve().parents[1]
PREVIEWS = ROOT / 'previews'
GALLERY = PREVIEWS / 'expressions'

SCALE = 3

# Mirror of Motion.js EXPRESSIONS (ear posture degrees, outward-positive)
# plus the personality note shown next to each card. Keep in sync by hand
# only when Motion.js changes; the animation.test.cjs suite guards the data.
EXPRESSIONS = [
    ('idle',         0.0, 'Neutral',        'Resting watchful face. The default between moments.'),
    ('content',      1.0, 'Content',        'Soft lids after petting or a warm beat. Ears relax outward.'),
    ('curious',     -1.5, 'Curious',        'Eyes wide, ears pricked forward at something new.'),
    ('playful',     -0.5, 'Playful',        'One wink up, ready for mischief.'),
    ('sleepy',       1.5, 'Sleepy',         'Heavy lids, ears loose. Surfaces at night and in daydreams.'),
    ('affectionate', 2.2, 'Affectionate',   'Narrowed eyes and relaxed ears when the moment is tender.'),
    ('surprised',    2.5, 'Surprised',      'Big eyes, ears up and slightly back. Rare and brief.'),
    ('annoyed',      3.2, 'Mildly annoyed', 'Half-lidded stare, ears wide. One in a long while.'),
]
EAR_PIVOTS = {'earL': (46, 48), 'earR': (98, 48)}


def expression_frame(name, ear, gaze=0.0, extra_face=None):
    f = frame(name, 'rest', extra_face or name, wag=2)
    for layer, sign in (('earL', -1), ('earR', 1)):
        kind, deg, ox, oy = f[layer][0]
        f[layer] = [(kind, deg + ear * sign, ox, oy)]
    if gaze:
        kind, deg, ox, oy = f['head'][0]
        f['head'] = [(kind, deg + gaze * 2.2, ox, oy)]
    return f


def main():
    GALLERY.mkdir(exist_ok=True)
    cards = []
    for face, ear, label, note in EXPRESSIONS:
        img = render_frame(expression_frame(face, ear), SCALE)
        out = GALLERY / f'{face}.png'
        img.save(str(out))
        cards.append((face, label, note))
    # Slow-blink stages and gaze variants for the animated demos.
    stages = {
        'idle': expression_frame('idle', 0.0),
        'idle-half': expression_frame('idle', 0.0, extra_face='idle-half'),
        'blink': expression_frame('blink', 0.0, extra_face='blink'),
        'content': expression_frame('content', 1.0),
        'content-half': expression_frame('content', 1.0, extra_face='content-half'),
        'idle-glL': expression_frame('idle', 0.0, gaze=-0.9, extra_face='idle-glL'),
        'idle-glR': expression_frame('idle', 0.0, gaze=0.9, extra_face='idle-glR'),
        'curious': expression_frame('curious', -1.5),
    }
    for key, f in stages.items():
        render_frame(f, SCALE).save(str(GALLERY / f'{key}.png'))

    grid = '\n'.join(
        '<figure><img src="expressions/%s.png" width="240" height="216">'
        '<figcaption><b>%s</b><span>%s</span></figcaption></figure>'
        % (face, label, note)
        for face, label, note in cards)

    html = """<!doctype html>
<meta charset="utf-8"><title>Miso expression gallery (dev)</title>
<style>
body{background:#11111b;color:#cdd6f4;font-family:sans-serif;margin:24px}
h1 code{color:#a6e3a1;font-size:14px}
.grid{display:flex;flex-wrap:wrap;gap:16px}
figure{margin:0;background:#181825;border-radius:12px;padding:10px}
figcaption{display:flex;flex-direction:column;gap:4px;padding-top:6px}
figcaption b{color:#89b4fa}
figcaption span{font-size:12px;color:#a6adc8;max-width:240px}
.demos{display:flex;gap:24px;flex-wrap:wrap;margin-top:24px}
.demo{background:#181825;border-radius:12px;padding:12px;text-align:center}
.stage{position:relative;width:240px;height:216px;margin:0 auto}
.stage img{position:absolute;left:0;top:0;opacity:0}
.blink-slow .a{animation:inA 3.6s infinite}
.blink-slow .b{animation:inB 3.6s infinite}
.blink-slow .c{animation:inC 3.6s infinite}
@keyframes inA{0%%,55%%{opacity:1}62%%,90%%{opacity:0}97%%{opacity:1}}
@keyframes inB{0%%,55%%{opacity:0}62%%,68%%{opacity:1}75%%,90%%{opacity:0}}
@keyframes inC{0%%,55%%{opacity:0}75%%,90%%{opacity:1}97%%{opacity:0}}
.glance .g{animation:gl 6s infinite}
@keyframes gl{0%%,40%%{opacity:0}48%%,60%%{opacity:1}68%%,100%%{opacity:0}}
.swap .s{animation:sw 5s infinite}
@keyframes sw{0%%,35%%{opacity:0}45%%,90%%{opacity:1}100%%{opacity:0}}
p.hint{color:#94e2d5;font-size:12px}
</style>
<h1>Miso expression gallery <code>v0.9.2 dev</code></h1>
<p>All eight expressions, rendered on the real idle rig with expression ear
posture mirrored from Motion.js. Faces swap at blink boundaries in-app;
here they are shown at rest.</p>
<div class="grid">%s</div>
<h2>Restrained behaviours (CSS approximations)</h2>
<div class="demos">
<div class="demo"><div class="stage blink-slow">
<img class="a" src="expressions/content.png"><img class="b" src="expressions/content-half.png"><img class="c" src="expressions/blink.png">
</div><p class="hint">slow blink: half-lid → gently shut → half-lid open</p></div>
<div class="demo"><div class="stage glance">
<img src="expressions/idle.png"><img class="g" src="expressions/idle-glR.png">
</div><p class="hint">a glance: brief, then she disengages on her own</p></div>
<div class="demo"><div class="stage swap">
<img src="expressions/idle.png"><img class="s" src="expressions/curious.png">
</div><p class="hint">face swaps land at a blink, never mid-stare</p></div>
</div>
""" % grid
    (PREVIEWS / 'expression-gallery.html').write_text(html)
    print('PASS: expression gallery built: %d expressions at previews/expression-gallery.html'
          % len(cards))
    return 0


if __name__ == '__main__':
    sys.exit(main())
