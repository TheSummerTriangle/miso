#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate Miso's artwork: master pose SVGs, rig layers and the dev preview.

Every part of Miso is defined once here as a small helper that returns SVG
fragments. The same fragments compose both the whole-character pose files
(contents/images/*.svg) and the independently animatable rig layers
(contents/images/rig/*.svg), so the two can never drift apart. The dev-only
side-by-side pose preview (previews/preview.html) is generated from the very
same layer files, so what you compare in the browser is what ships.

Art direction: original vector shapes in a Catppuccin-inspired palette,
flat fills with restrained two-tone shading (no gradients, no filters —
everything stays inside the Qt SVG subset and stays cheap to render).
"""
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / 'contents' / 'images'
RIG = IMAGES / 'rig'
PREVIEWS = ROOT / 'previews'

W, H = 160, 144

# --- palette (Catppuccin-inspired, Mocha-based) -----------------------------
FUR = '#45475a'          # charcoal fur
FUR_EDGE = '#313244'     # outline
FUR_DARK = '#11111b'     # shading (used at low opacity)
FUR_LIGHT = '#585b70'    # restrained fur highlight
CREAM = '#f5e0dc'        # facial markings / paws / chest
CREAM_EDGE = '#dcc3bc'   # paw toe separations (soft, not ink)
INNEAR = '#eba0ac'       # inner ear
INNEAR_DEEP = '#c97e8f'  # inner ear depth
NOSE = '#b58391'
NOSE_LIGHT = '#d3a2b0'
BLUSH = '#eba0ac'
IRIS = '#fab387'         # warm amber eyes, complement to the teal scarf
IRIS_EDGE = '#2a2b3a'
PUPIL = '#1b1c28'
EYE_LIGHT = '#fff8ef'
LID = '#2a2b3a'
WHISKER = '#9399b2'
MOUTH = '#4b4e63'
SCARF = '#94e2d5'        # pastel scarf
SCARF_EDGE = '#74bdb3'
SCARF_LIGHT = '#c8f2e9'


def _f(v):
    s = ('%.2f' % v).rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'


def P(*pts):
    return ' '.join(_f(x) + ',' + _f(y) for x, y in pts)


# --- geometry helpers --------------------------------------------------------

def _cubic(p0, c1, c2, p1, t):
    u = 1 - t
    x = u*u*u*p0[0] + 3*u*u*t*c1[0] + 3*u*t*t*c2[0] + t*t*t*p1[0]
    y = u*u*u*p0[1] + 3*u*u*t*c1[1] + 3*u*t*t*c2[1] + t*t*t*p1[1]
    return (x, y)


def _cubic_d(p0, c1, c2, p1, t):
    u = 1 - t
    x = 3*u*u*(c1[0]-p0[0]) + 6*u*t*(c2[0]-c1[0]) + 3*t*t*(p1[0]-c2[0])
    y = 3*u*u*(c1[1]-p0[1]) + 6*u*t*(c2[1]-c1[1]) + 3*t*t*(p1[1]-c2[1])
    return (x, y)


def _tail_segments():
    a = ((103, 110), (133, 114), (147, 99), (144, 83))
    b = ((144, 83), (141.5, 69), (131, 60.5), (122, 63.5))
    return (a, b)


def tail_outline(steps=26):
    """Tapered filled tail from two cubic centerline segments."""
    segs = _tail_segments()
    left, right, mid = [], [], []
    n = steps * 2
    for i in range(n + 1):
        u = i / n
        seg = segs[0] if u <= 0.5 else segs[1]
        t = u * 2 if u <= 0.5 else (u - 0.5) * 2
        p = _cubic(*seg, t)
        d = _cubic_d(*seg, t)
        ln = math.hypot(d[0], d[1]) or 1.0
        nx, ny = -d[1] / ln, d[0] / ln
        hw = 6.4 - 4.0 * (u ** 1.35)
        left.append((p[0] + nx * hw, p[1] + ny * hw))
        right.append((p[0] - nx * hw, p[1] - ny * hw))
        mid.append((p, hw, d))
    tip_p, tip_hw, tip_d = mid[-1]
    tl = math.hypot(tip_d[0], tip_d[1]) or 1.0
    cap = (tip_p[0] + tip_d[0] / tl * tip_hw, tip_p[1] + tip_d[1] / tl * tip_hw)
    d = 'M' + _f(left[0][0]) + ' ' + _f(left[0][1])
    for x, y in left[1:]:
        d += ' L' + _f(x) + ' ' + _f(y)
    d += ' Q' + _f(cap[0]) + ' ' + _f(cap[1]) + ' ' + _f(right[-1][0]) + ' ' + _f(right[-1][1])
    for x, y in reversed(right[:-1]):
        d += ' L' + _f(x) + ' ' + _f(y)
    return d + ' Z'


def tail_shine():
    """A restrained highlight line along the inner upper edge of the tail."""
    segs = _tail_segments()
    pts = []
    n = 16
    for i in range(n + 1):
        u = 0.16 + 0.62 * i / n
        seg = segs[0] if u <= 0.5 else segs[1]
        t = u * 2 if u <= 0.5 else (u - 0.5) * 2
        p = _cubic(*seg, t)
        pts.append((p[0] - 2.4, p[1] - 2.2))
    d = 'M' + ' L'.join(_f(x) + ' ' + _f(y) for x, y in pts)
    return d


def mirror_frag(frags, axis=72.0):
    """Mirror fragments horizontally about x=axis (they must be mirror-safe)."""
    out = []
    for s in frags:
        s = s.replace('$MX', '')
        out.append(s)
    return out


def mx(x, axis=72.0):
    return 2 * axis - x


# --- layers ------------------------------------------------------------------

def shadow():
    return [
        f'<ellipse cx="77" cy="128" rx="46" ry="7" fill="{FUR_DARK}" opacity=".16"/>',
        f'<ellipse cx="76" cy="127" rx="34" ry="5" fill="{FUR_DARK}" opacity=".28"/>',
    ]


def tail():
    return [
        f'<path d="{tail_outline()}" fill="{FUR}" stroke="{FUR_EDGE}" stroke-width="2" stroke-linejoin="round"/>',
        f'<path d="{tail_shine()}" fill="none" stroke="{FUR_LIGHT}" stroke-width="2.6" stroke-linecap="round" opacity=".45"/>',
    ]


def torso():
    body = ('M40.5 97 C39.5 84 53 76.5 74 76.5 C96 76.5 112.5 84.5 112.5 100.5 '
            'C112.5 113 103 121 90 123.2 C68 127 45 124 40.5 112 Z')
    return [
        f'<path d="{body}" fill="{FUR}" stroke="{FUR_EDGE}" stroke-width="2.2" stroke-linejoin="round"/>',
        f'<path d="M48 92 C52 83 62 78 74 77.6" fill="none" stroke="{FUR_LIGHT}" stroke-width="2.8" stroke-linecap="round" opacity=".5"/>',
        f'<ellipse cx="74" cy="119.5" rx="27" ry="4.6" fill="{FUR_DARK}" opacity=".10"/>',
        f'<path d="M108 92 C110 99 109 108 102 116" fill="none" stroke="{FUR_DARK}" stroke-width="4" stroke-linecap="round" opacity=".10"/>',
        f'<path d="M48 104 Q73 111 98 104" fill="none" stroke="{FUR_DARK}" stroke-width="5" stroke-linecap="round" opacity=".16"/>',
        f'<path d="M60 103 Q74 99 88 103 Q89.5 113 74 116.8 Q58.5 113 60 103 Z" fill="{CREAM}"/>',
    ]


def paw(side):
    cx = 56.5 if side == 'left' else 90.5
    return [
        f'<ellipse cx="{_f(cx)}" cy="118.5" rx="11.2" ry="5.8" fill="{CREAM}" stroke="{FUR_EDGE}" stroke-width="1.6"/>',
        f'<path d="M{_f(cx-3.6)} 115.6 L{_f(cx-4)} 120.4 M{_f(cx+3.4)} 115.4 L{_f(cx+3.9)} 120.4" stroke="{CREAM_EDGE}" stroke-width="1.5" stroke-linecap="round" fill="none"/>',
    ]


def ear(side):
    """One ear. The rig rotates these around their base on the skull line,
    so left and right must stay separate parts; the masters draw both."""
    if STYLE_NAME == "classic":
        # The v0.8.1 ears: simple filled triangles with a lighter inner trio.
        l_out = 'M35 49 Q30 30 37 16 Q42 11 48 19 L64 35 Z'
        l_in = 'M40 38 L42 22 L54 36 Z'
        if side == 'left':
            o, i = l_out, l_in
        else:
            o = f'M{_f(mx(35))} 49 Q{_f(mx(30))} 30 {_f(mx(37))} 16 Q{_f(mx(42))} 11 {_f(mx(48))} 19 L{_f(mx(64))} 35 Z'
            i = f'M{_f(mx(40))} 38 L{_f(mx(42))} 22 L{_f(mx(54))} 36 Z'
        return [
            f'<path d="{o}" fill="{FUR}" stroke="{FUR_EDGE}" stroke-width="2.2" stroke-linejoin="round"/>',
            f'<path d="{i}" fill="{INNEAR}" opacity=".78"/>',
        ]
    l_out = 'M33.5 52 Q29.5 30 37 16 Q40.5 11.5 45 17 L62.5 38 Q46 36 33.5 52 Z'
    l_in = 'M38.8 47.5 Q35.2 33 39.8 21.5 Q41.8 17.8 45 21.8 L56.5 36.8 Q46 36 38.8 47.5 Z'
    l_deep = 'M39.8 45 Q37.8 37.5 39.6 30.5 L49.5 37.6 Q44 37 39.8 45 Z'
    l_fluff = 'M41.5 40.5 Q43.5 33.5 46.5 28.5'
    if side == 'left':
        o, i, dp, fl = l_out, l_in, l_deep, l_fluff
    else:
        o = f'M{_f(mx(33.5))} 52 Q{_f(mx(29.5))} 30 {_f(mx(37))} 16 Q{_f(mx(40.5))} 11.5 {_f(mx(45))} 17 L{_f(mx(62.5))} 38 Q{_f(mx(46))} 36 {_f(mx(33.5))} 52 Z'
        i = f'M{_f(mx(38.8))} 47.5 Q{_f(mx(35.2))} 33 {_f(mx(39.8))} 21.5 Q{_f(mx(41.8))} 17.8 {_f(mx(45))} 21.8 L{_f(mx(56.5))} 36.8 Q{_f(mx(46))} 36 {_f(mx(38.8))} 47.5 Z'
        dp = f'M{_f(mx(39.8))} 45 Q{_f(mx(37.8))} 37.5 {_f(mx(39.6))} 30.5 L{_f(mx(49.5))} 37.6 Q{_f(mx(44))} 37 {_f(mx(39.8))} 45 Z'
        fl = f'M{_f(mx(41.5))} 40.5 Q{_f(mx(43.5))} 33.5 {_f(mx(46.5))} 28.5'
    return [
        f'<path d="{o}" fill="{FUR}" stroke="{FUR_EDGE}" stroke-width="2.2" stroke-linejoin="round"/>',
        f'<path d="{i}" fill="{INNEAR}" opacity=".88"/>',
        f'<path d="{dp}" fill="{INNEAR_DEEP}" opacity=".5"/>',
        f'<path d="{fl}" fill="none" stroke="{CREAM}" stroke-width="1.6" stroke-linecap="round" opacity=".5"/>',
    ]


def ears():
    return ear('left') + ear('right')


def head_shape():
    if STYLE_NAME == "classic":
        # The v0.8.1 skull: rounder, no cheek tufts and no crown strokes,
        # with the small forehead chevron that anchored her expression.
        outline = ('M30 65 C30 42 47 32 72 32 C98 32 115 43 115 65 '
                   'C115 86 97 96 72 96 C47 96 30 86 30 65Z')
        return [
            f'<path d="{outline}" fill="{FUR}" stroke="{FUR_EDGE}" stroke-width="2.2" stroke-linejoin="round"/>',
            f'<path d="M66 38 L71 44 L76 38" stroke="{WHISKER}" stroke-width="2" fill="none" stroke-linecap="round"/>',
        ]
    outline = ('M72 31.5 C52 31.5 38.5 40 33.5 53 C31.5 58.5 30 64.5 29 70 '
               'L26.6 74.6 L30.6 76.2 C31.6 82.6 35 88.6 43 92.6 C51 96.4 62 97 72 97 '
               'C82 97 93 96.4 101 92.6 C109 88.6 112.4 82.6 113.4 76.2 L117.4 74.6 '
               'L115 70 C114 64.5 112.5 58.5 110.5 53 C105.5 40 92 31.5 72 31.5 Z')
    return [
        f'<path d="{outline}" fill="{FUR}" stroke="{FUR_EDGE}" stroke-width="2.2" stroke-linejoin="round"/>',
        f'<path d="M48 45 C55 37 63 33.8 71 33.4" fill="none" stroke="{FUR_LIGHT}" stroke-width="2.6" stroke-linecap="round" opacity=".45"/>',
        f'<path d="M67 40 Q69 32.5 72.5 30.5 M74.5 40 Q77 33 80 31" fill="none" stroke="{FUR_LIGHT}" stroke-width="1.8" stroke-linecap="round" opacity=".6"/>',
        f'<path d="M33.5 80 C42 89.5 55 94.6 72 94.6 C89 94.6 102 89.5 110.5 80" fill="none" stroke="{FUR_DARK}" stroke-width="4.5" stroke-linecap="round" opacity=".10"/>',
    ]


def markings():
    mask = ('M40 66 C40 52 49 45.5 57.5 46.5 C64 47 68.8 50.5 72 54.5 '
            'C75.2 50.5 80 47 86.5 46.5 C95 45.5 104 52 104 66 '
            'C104 82 90.5 90 72 90 C53.5 90 40 82 40 66 Z')
    return [
        f'<path d="{mask}" fill="{CREAM}"/>',
    ]


def blush():
    brx, bry, bop = style()['blush']
    return [
        f'<ellipse cx="44" cy="77" rx="{brx}" ry="{bry}" fill="{BLUSH}" opacity="{bop}"/>',
        f'<ellipse cx="100" cy="77" rx="{brx}" ry="{bry}" fill="{BLUSH}" opacity="{bop}"/>',
    ]


def whiskers():
    if not style()['whiskers']:
        return []  # the v0.8.1 face had no whisker strokes
    return [
        f'<path d="M40.5 70.5 L28 68.5 M40.5 75.5 L28.5 77.5 M103.5 70.5 L116 68.5 M103.5 75.5 L115.5 77.5" '
        f'stroke="{WHISKER}" stroke-width="1.6" stroke-linecap="round" fill="none" opacity="{style()["whisker_op"]}"/>',
    ]


def nose():
    if style()['nose'] == 'classic':
        # The exact v0.8.1 nose: a soft triangle, a touch wider than the
        # current one and without the gloss tick.
        return [
            f'<path d="M68 73 Q72 71 76 73 L72 77Z" fill="{NOSE}"/>',
        ]
    return [
        f'<path d="M69 72.5 Q72 71.4 75 72.5 Q75.7 74.9 72 77.2 Q68.3 74.9 69 72.5 Z" fill="{NOSE}"/>',
        f'<path d="M70.3 72.7 Q72 72 73.7 72.7" fill="none" stroke="{NOSE_LIGHT}" stroke-width="1" stroke-linecap="round" opacity=".8"/>',
    ]


# Eye forms are parameters, not hand-drawn duplicates: one almond with a
# relaxed lid line, sized so the pupil reads as a soft oval rather than an
# intense slit. `lid` lowers the upper eyelid over the iris (0 open, 1 shut),
# which is how resting, sleepy, annoyed and half-blink faces stay perfectly
# proportional to the open face — the lid is geometry, not a redraw.
EYE_FORMS = {
    # v0.9.x look, kept so the pre-0.9.3 face stays reproducible for the
    # comparison gallery: big bright amber rings, twin highlights.
    'current': {
        'open':  dict(rx=5.4, ry=5.7, prx=2.3, pry=2.6, hr=1.6, er=0.75),
        'wide':  dict(rx=5.6, ry=6.0, prx=2.4, pry=2.8, hr=1.65, er=0.8),
        'big':   dict(rx=5.9, ry=6.5, prx=1.7, pry=2.2, hr=1.5, er=0.8),
    },
    # v0.8.1 recovery: small dark almond eyes (rx4.3/ry6 single ellipse, one
    # 1.4px highlight, generous blush), no lid line and no lashes at rest.
    'classic': {
        'open':  dict(rx=4.2, ry=5.6, prx=2.0, pry=2.3, hr=1.25, er=0.0),
        'wide':  dict(rx=4.5, ry=6.0, prx=2.1, pry=2.4, hr=1.3, er=0.0),
        'big':   dict(rx=4.8, ry=6.4, prx=1.7, pry=2.2, hr=1.2, er=0.0),
    },
    # Provisional 0.9.3 default: smaller, rounder openings with an amber ring
    # narrowed by a fuller round pupil, gently lowered lids, one dominant
    # highlight and a whisper of a second, softer blush. Resting lid is up
    # everywhere so the face never stares.
    'cozy': {
        'open':  dict(rx=4.6, ry=4.9, prx=2.05, pry=2.15, hr=1.35, er=0.45),
        'wide':  dict(rx=5.0, ry=5.2, prx=2.1, pry=2.3, hr=1.4, er=0.5),
        'big':   dict(rx=5.4, ry=5.7, prx=1.75, pry=2.1, hr=1.3, er=0.5),
    },
    # v0.9 identity kept (amber irises, lash ticks) with the stare corrected:
    # openings trimmed ~10%, pupils rounder, second highlight tamed.
    'modern': {
        'open':  dict(rx=4.9, ry=5.2, prx=2.1, pry=2.35, hr=1.45, er=0.5),
        'wide':  dict(rx=5.15, ry=5.5, prx=2.2, pry=2.5, hr=1.5, er=0.55),
        'big':   dict(rx=5.5, ry=5.9, prx=1.75, pry=2.15, hr=1.35, er=0.55),
    },
}

# Non-eye knobs per style: colors, per-face resting lids (override FACE_FORM),
# lid line weight (0 = no lid line at all), lash ticks, lower-lid hint, the
# second highlight's opacity, blush, nose and mouth shapes, whisker ink.
STYLE_KNOBS = {
    'current': dict(
        iris=IRIS, iris_edge=IRIS_EDGE, iris_stroke=1.5, pupil=PUPIL,
        er_op=.85, lid_line=1.9, lid_dome=4.2, lash=True, hint=True,
        lids={}, blush=(6.8, 3.4, .5), nose='soft', mouth='soft', whisker_op=.55,
        whiskers=True),
    'classic': dict(
        iris=FUR_EDGE, iris_edge=FUR_EDGE, iris_stroke=0, pupil=FUR_DARK,
        er_op=0, lid_line=0, lid_dome=4.2, lash=False, hint=False,
        lids={'idle': 0.0, 'left': 0.0, 'right': 0.0, 'curious': 0.0,
              'playful': 0.0, 'surprised': 0.0, 'content': 0.45,
              'sleepy': 0.70, 'annoyed': 0.40},
        blush=(6.0, 3.0, .75), nose='classic', mouth='classic', whisker_op=.6,
        whiskers=False),
    'cozy': dict(
        iris=IRIS, iris_edge=IRIS_EDGE, iris_stroke=1.2, pupil=PUPIL,
        er_op=.55, lid_line=1.7, lid_dome=4.6, lash=True, hint=True,
        lids={'idle': .20, 'left': .20, 'right': .20, 'curious': .05,
              'playful': .12, 'surprised': .12, 'content': .55,
              'sleepy': .75, 'annoyed': .45},
        blush=(6.4, 3.2, .6), nose='soft', mouth='soft', whisker_op=.5,
        whiskers=True),
    'modern': dict(
        iris=IRIS, iris_edge=IRIS_EDGE, iris_stroke=1.2, pupil=PUPIL,
        er_op=.6, lid_line=1.8, lid_dome=4.2, lash=True, hint=True,
        lids={'idle': .10, 'left': .10, 'right': .10, 'curious': 0.0,
              'playful': .08, 'surprised': .05, 'content': .52,
              'sleepy': .72, 'annoyed': .40},
        blush=(6.6, 3.3, .5), nose='soft', mouth='soft', whisker_op=.55,
        whiskers=True),
}

DEFAULT_STYLE = 'cozy'
STYLE_NAME = DEFAULT_STYLE


def set_style(name):
    global STYLE_NAME
    if name not in EYE_FORMS:
        raise ValueError(f'unknown visual style {name!r}')
    STYLE_NAME = name


def style():
    return STYLE_KNOBS[STYLE_NAME]

# expression -> (eye form, resting lid, mouth)
FACE_FORM = {
    'idle':      ('open', 0.06, 'soft'),
    'curious':   ('wide', 0.0, 'curious'),
    'content':   ('open', 0.50, 'content'),
    'playful':   ('wide', 0.10, 'playful'),
    'sleepy':    ('open', 0.72, 'sleepy'),
    'surprised': ('big', 0.0, 'surprised'),
    'annoyed':   ('open', 0.38, 'annoyed'),
    'affectionate': ('closed-up', 0.0, 'affectionate'),
}


def eye(cx, cy, form, gaze=0, lid=0.0, outer=-1):
    """One eye. form: open | wide | big | closed-down | closed-up.
    lid in [0,1] lowers the upper lid over the iris; `outer` is the side the
    lash tick leans to (-1 left eye, +1 right eye)."""
    out = []
    g = gaze
    st = style()
    forms = EYE_FORMS[STYLE_NAME]
    if form in forms:
        f = forms[form]
        rx, ry = f['rx'], f['ry']
        edge = (f' stroke="{st["iris_edge"]}" stroke-width="{st["iris_stroke"]}"'
                if st['iris_stroke'] else '')
        out.append(f'<ellipse cx="{_f(cx+g)}" cy="{_f(cy+0.2)}" rx="{rx}" ry="{ry}" fill="{st["iris"]}"{edge}/>')
        out.append(f'<ellipse cx="{_f(cx+g*1.4)}" cy="{_f(cy+0.5)}" rx="{_f(f["prx"])}" ry="{_f(f["pry"])}" fill="{st["pupil"]}"/>')
        out.append(f'<circle cx="{_f(cx+g-1.6)}" cy="{_f(cy-2.5)}" r="{_f(f["hr"])}" fill="{EYE_LIGHT}"/>')
        if f['er'] >= 0.05:
            out.append(f'<circle cx="{_f(cx+g+1.8)}" cy="{_f(cy+2.4)}" r="{_f(f["er"])}" fill="{EYE_LIGHT}" opacity="{st["er_op"]}"/>')
        if st['hint']:
            # A hint of lower lid keeps the eye almond instead of round.
            out.append(f'<path d="M{_f(cx-rx*0.62)} {_f(cy+ry+0.9)} Q{_f(cx)} {_f(cy+ry+1.7)} {_f(cx+rx*0.5)} {_f(cy+ry+0.8)}" '
                       f'fill="none" stroke="{WHISKER}" stroke-width="1.1" stroke-linecap="round" opacity=".35"/>')
        if lid > 0.03:
            # The lid is a cream occluder (same fill as the facial marking,
            # so it seams invisibly) with a domed lower edge and a lid line.
            lid_y = cy - ry + lid * 2 * ry
            dome = st['lid_dome']
            cut = f'L{_f(cx+rx+1.6)} {_f(lid_y)} Q{_f(cx)} {_f(lid_y-dome)} {_f(cx-rx-1.6)} {_f(lid_y)} Z'
            out.append(f'<path d="M{_f(cx-rx-1.6)} {_f(cy-ry-4)} L{_f(cx+rx+1.6)} {_f(cy-ry-4)} {cut}" fill="{CREAM}"/>')
            if st['lid_line']:
                out.append(f'<path d="M{_f(cx-rx-1.6)} {_f(lid_y)} Q{_f(cx)} {_f(lid_y-dome)} {_f(cx+rx+1.6)} {_f(lid_y)}" '
                           f'fill="none" stroke="{LID}" stroke-width="{st["lid_line"]}" stroke-linecap="round"/>')
        elif st['lid_line']:
            lid_y = cy - 3.0
            out.append(f'<path d="M{_f(cx-rx)} {_f(lid_y)} Q{_f(cx)} {_f(cy-ry-2.9)} {_f(cx+rx)} {_f(lid_y)}" '
                       f'fill="none" stroke="{LID}" stroke-width="{st["lid_line"]}" stroke-linecap="round"/>')
        if st['lash']:
            # A short lash tick at the outer corner: the lid carries expression.
            tick = cx + outer * (rx + 2.4)
            tick_y = (cy - ry + lid * 2 * ry) if lid > 0.03 else cy - 3.4
            out.append(f'<path d="M{_f(cx+outer*(rx+0.3))} {_f(tick_y+0.4)} L{_f(tick)} {_f(tick_y-1.4)}" '
                       f'fill="none" stroke="{LID}" stroke-width="1.5" stroke-linecap="round" opacity=".85"/>')
    elif form == 'closed-down':
        out.append(f'<path d="M{_f(cx-5.6)} {_f(cy-0.4)} Q{_f(cx)} {_f(cy+3.6)} {_f(cx+5.6)} {_f(cy-0.4)}" '
                   f'fill="none" stroke="{LID}" stroke-width="2.5" stroke-linecap="round"/>')
        out.append(f'<path d="M{_f(cx-5.6)} {_f(cy-0.4)} L{_f(cx-7.2)} {_f(cy+0.9)}" '
                   f'fill="none" stroke="{LID}" stroke-width="1.6" stroke-linecap="round" opacity=".8"/>')
    elif form == 'closed-up':
        out.append(f'<path d="M{_f(cx-6)} {_f(cy+1.6)} Q{_f(cx)} {_f(cy-4.4)} {_f(cx+6)} {_f(cy+1.6)}" '
                   f'fill="none" stroke="{LID}" stroke-width="2.7" stroke-linecap="round"/>')
        out.append(f'<path d="M{_f(cx-6)} {_f(cy+1.6)} L{_f(cx-8)} {_f(cy-0.2)} M{_f(cx+6)} {_f(cy+1.6)} L{_f(cx+8)} {_f(cy-0.2)}" '
                   f'fill="none" stroke="{LID}" stroke-width="1.6" stroke-linecap="round" opacity=".8"/>')
    return out


def mouth(name):
    """One mouth per face, anchored on the same three points so expressions
    stay consistent."""
    if style()['mouth'] == 'classic' and name in ('soft', 'happy', 'affectionate'):
        # The v0.8.1 w-mouth: slightly wider and lower, in the outline ink.
        return [f'<path d="M65 79 Q68 84 72 79 Q76 84 79 79" fill="none" stroke="{FUR_EDGE}" stroke-width="2.4" stroke-linecap="round"/>']
    if name == 'curious':
        return [
            f'<ellipse cx="72" cy="80.6" rx="4.3" ry="3.4" fill="{MOUTH}"/>',
            f'<ellipse cx="72" cy="81.9" rx="2.6" ry="1.7" fill="{INNEAR}"/>',
            f'<path d="M72 77.2 L72 78.4" stroke="{MOUTH}" stroke-width="1.8" stroke-linecap="round" fill="none"/>',
        ]
    if name == 'sleep':
        return [f'<path d="M67.5 79 Q72 81.8 76.5 79" fill="none" stroke="{MOUTH}" stroke-width="2.2" stroke-linecap="round"/>']
    if name in ('happy', 'affectionate'):
        return [f'<path d="M66 78.6 Q69 82.4 72 79.4 Q75 82.4 78 78.6" fill="none" stroke="{MOUTH}" stroke-width="2.3" stroke-linecap="round"/>']
    if name == 'content':
        return [f'<path d="M67.5 78.8 Q72 81.4 76.5 78.8" fill="none" stroke="{MOUTH}" stroke-width="2.2" stroke-linecap="round"/>']
    if name == 'playful':
        return [f'<path d="M67.5 79 Q71.5 81.8 76.5 78.2" fill="none" stroke="{MOUTH}" stroke-width="2.2" stroke-linecap="round"/>']
    if name == 'sleepy':
        return [f'<path d="M69.5 79.2 Q72 80.6 74.5 79.2" fill="none" stroke="{MOUTH}" stroke-width="2" stroke-linecap="round"/>']
    if name == 'surprised':
        return [
            f'<ellipse cx="72" cy="79.6" rx="3" ry="2.6" fill="{MOUTH}"/>',
            f'<ellipse cx="72" cy="80.4" rx="1.6" ry="1.2" fill="{INNEAR}" opacity=".8"/>',
        ]
    if name == 'annoyed':
        return [f'<path d="M67.8 80.2 Q72 78.6 76.2 80.2" fill="none" stroke="{MOUTH}" stroke-width="2.2" stroke-linecap="round"/>']
    # 'soft' — the resting w-mouth, kept identical in shape to v0.9.x
    return [f'<path d="M66 78.6 Q69 82.2 72 79.3 Q75 82.2 78 78.6" fill="none" stroke="{MOUTH}" stroke-width="2.2" stroke-linecap="round"/>']


def face(name, half=False, gaze=0):
    """Face-specific elements: eyes + mouth, for one expression layer.
    half=True lowers the lids one blink-stage further (slow-blink staging);
    gaze shifts the irises (-2.6 left, +2.6 right)."""
    EY = 64
    L, R = 56, 88
    if name in ('idle', 'left', 'right', 'blink', 'curious', 'happy', 'sleep'):
        form = {'idle': 'open', 'left': 'open', 'right': 'open', 'blink': 'closed-down',
                'curious': 'wide', 'happy': 'closed-up', 'sleep': 'closed-down'}[name]
        lid = 0.06 if name == 'idle' else 0.0
        mouth_name = name if name not in ('left', 'right') else 'soft'
        gaze = {'left': -2.6, 'right': 2.6}.get(name, gaze)
    else:
        form, lid, mouth_name = FACE_FORM[name]
    lid = style()['lids'].get(name, lid)
    if half and form in EYE_FORMS[STYLE_NAME]:
        lid = min(0.88, lid + 0.45)
    out = []
    if name == 'playful':
        # A wink: the left eye closed up, the right bright and open.
        out += eye(L, EY, 'closed-up', 0, 0, -1)
        out += eye(R, EY, form, gaze, lid, 1)
    else:
        out += eye(L, EY, form, gaze if form in EYE_FORMS[STYLE_NAME] else 0,
                   lid if form in EYE_FORMS[STYLE_NAME] else 0, -1)
        out += eye(R, EY, form, gaze if form in EYE_FORMS[STYLE_NAME] else 0,
                   lid if form in EYE_FORMS[STYLE_NAME] else 0, 1)
    out += mouth(mouth_name)
    return out


def scarf_band():
    band = 'M45.5 90.5 Q73 99.5 100.5 90.5 L99 103.5 Q73 110.5 47 103.5 Z'
    return [
        f'<path d="{band}" fill="{SCARF}" stroke="{SCARF_EDGE}" stroke-width="1.4" stroke-linejoin="round"/>',
        f'<path d="M57 94.6 Q56 99.2 56.5 105.6 M72 96.8 Q71.4 102 72 108.4 M87 95.2 Q88 100 87.5 106.6" '
        f'fill="none" stroke="{SCARF_EDGE}" stroke-width="1.5" stroke-linecap="round" opacity=".75"/>',
        f'<path d="M49 92.9 Q73 100.9 97 92.9" fill="none" stroke="{SCARF_LIGHT}" stroke-width="1.8" stroke-linecap="round" opacity=".8"/>',
        f'<ellipse cx="95.5" cy="101.5" rx="5.6" ry="4.6" fill="{SCARF}" stroke="{SCARF_EDGE}" stroke-width="1.4"/>',
        f'<path d="M92.5 99.6 Q94.5 98.4 97 98.6" fill="none" stroke="{SCARF_LIGHT}" stroke-width="1.3" stroke-linecap="round" opacity=".8"/>',
    ]


def scarf_tip():
    tip = ('M91 102 C94.5 106 97.5 110.5 99 115.5 L100.8 112.6 L102.6 116.8 '
           'L104.6 113.4 L106 117.2 L107.5 116 C106 111 103.5 106 100 101 Z')
    return [
        f'<path d="{tip}" fill="{SCARF}" stroke="{SCARF_EDGE}" stroke-width="1.3" stroke-linejoin="round"/>',
        f'<path d="M94.5 103.6 Q98 108.5 100.2 113.4" fill="none" stroke="{SCARF_EDGE}" stroke-width="1.4" stroke-linecap="round" opacity=".75"/>',
        f'<path d="M92.3 104 Q95.6 108.8 97.8 113.6" fill="none" stroke="{SCARF_LIGHT}" stroke-width="1.2" stroke-linecap="round" opacity=".7"/>',
    ]


# --- assembly -----------------------------------------------------------------

def head_layer(face_name, half=False, gaze=0):
    # Ears are their own rig layers (they get secondary motion), so the head
    # layer draws without them; the master poses still include both ears.
    return (head_shape() + markings() + blush() + face(face_name, half, gaze)
            + nose() + whiskers())


def svg_doc(frags):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
            + '\n'.join('    ' + f for f in frags) + '\n</svg>\n')


def write(path, frags):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg_doc(frags), encoding='utf-8')


def paw_shift(frags, dy):
    return [f.replace('cy="118.5"', f'cy="{_f(118.5+dy)}"')
            .replace('115.6', _f(115.6+dy)).replace('120.4', _f(120.4+dy))
            .replace('115.4', _f(115.4+dy)).replace('120.4', _f(120.4+dy))
            .replace('118.5"', f'{_f(118.5+dy)}"') for f in frags]


def master(face_name, paw_dy=(0, 0), face_for_eyes=None):
    eyes = face_for_eyes or face_name
    frags = shadow() + tail() + torso()
    frags += paw_shift(paw('left'), paw_dy[0])
    frags += paw_shift(paw('right'), paw_dy[1])
    frags += ears() + head_shape() + markings() + blush() + face(eyes) + nose() + whiskers()
    frags += scarf_tip() + scarf_band()
    return frags


# Legacy faces keep their exact names (saved journal/story data). The eight
# engine expressions reuse idle/curious and add content/playful/sleepy/
# affectionate/surprised/annoyed; happy, blink, left and right stay as the
# Life.js story and walking faces.
FACES = ('idle', 'blink', 'curious', 'happy', 'sleep', 'left', 'right',
         'content', 'playful', 'sleepy', 'affectionate', 'surprised', 'annoyed')

# Half-lid stages for slow blinks and expression blends (only where the eye
# is open-based), and gaze-shifted copies for restrained cursor glances (only
# where the iris is visible enough for a shift to read). All generated from
# the same eye() geometry — no hand-maintained duplicates.
HALF_FACES = ('idle', 'curious', 'content', 'playful', 'sleepy', 'surprised', 'annoyed')
GAZE_FACES = ('idle', 'curious', 'content', 'playful', 'surprised', 'annoyed')


def head_variants():
    """(layer_name, face_name, half, gaze) for every head layer to emit."""
    yield from ((f, f, False, 0) for f in FACES)
    yield from ((f + '-half', f, True, 0) for f in HALF_FACES)
    for f in GAZE_FACES:
        yield (f + '-glL', f, False, -2.6)
        yield (f + '-glR', f, False, 2.6)


def generate(rig_dir=RIG, images_dir=IMAGES):
    for name, frags in (('shadow', shadow()), ('tail', tail()), ('torso', torso()),
                        ('paw-left', paw('left')), ('paw-right', paw('right')),
                        ('ear-left', ear('left')), ('ear-right', ear('right')),
                        ('scarf', scarf_band()), ('scarf-tip', scarf_tip())):
        write(rig_dir / (name + '.svg'), frags)
    for layer, name, half, gaze in head_variants():
        write(rig_dir / ('head-' + layer + '.svg'), head_layer(name, half, gaze))
    for f in FACES:
        write(images_dir / (f + '.svg'), master(f))
    for d in ('left', 'right'):
        write(images_dir / (d + '-step1.svg'), master(d, (-3, 2.5), d))
        write(images_dir / (d + '-step2.svg'), master(d, (2.5, -3), d))


def candidates():
    """Dev-only copies of the non-default visual directions, kept for the
    owner to compare and switch to later. Only the head changes between
    styles, but masters are generated too so each candidate is standalone."""
    out = {}
    for name in ('classic', 'modern'):
        set_style(name)
        cand = PREVIEWS / 'candidates' / name
        generate(rig_dir=cand / 'rig', images_dir=cand)
        out[name] = cand
    set_style(DEFAULT_STYLE)
    return out


# --- dev-only side-by-side preview --------------------------------------------
# Uses the shared pose-frame table (tools/pose_frames.py) so the browser
# preview applies exactly the transforms MisoRig.qml applies at a static
# phase. Nested groups reproduce QML transform-list composition.

def _frag(svg_text):
    body = svg_text.split('>', 1)[1]
    return body.rsplit('</svg>', 1)[0].strip()


def _read(layer):
    return (RIG / (layer + '.svg')).read_text(encoding='utf-8')


def _g(inner, tr):
    """Wrap inner SVG in a <g> applying one transform (inner-to-outer order)."""
    if not tr:
        return inner
    kind = tr[0][0]
    parts = []
    origins = []
    for spec in tr:
        if spec[0] == 'translate':
            parts.append(f'translate({spec[1]}px,{spec[2]}px)')
        elif spec[0] == 'rotate':
            parts.append(f'rotate({spec[1]}deg)')
            origins.append((spec[2], spec[3]))
        elif spec[0] == 'scale':
            parts.append(f'scale({spec[1]},{spec[2]})')
            origins.append((spec[3], spec[4]))
    style = 'transform:' + ' '.join(parts)
    if origins:
        ox, oy = origins[-1]
        style += f';transform-origin:{_f(ox)}px {_f(oy)}px;transform-box:view-box'
    return f'<g style="{style}">{inner}</g>'


def _chain(inner, groups):
    """Apply transforms innermost first, one nested <g> per op, exactly like
    a QML transform list (first item innermost)."""
    g = inner
    for grp in groups:
        if not grp:
            continue
        ops = list(grp) if isinstance(grp[0], tuple) else [grp]
        for op in ops:
            g = _g(g, [op])
    return g


def pose_svg(frame, scale_w=160, scale_h=144):
    import pose_frames as pf
    head_specs = frame['head']
    layers = []
    for layer in pf.LAYER_ORDER:
        if layer == 'head':
            inner = _frag(_read('head-' + frame['face']))
            layers.append(_chain(inner, head_specs))
        elif layer == 'scarf-tip':
            inner = _frag(_read('scarf-tip'))
            layers.append(_chain(inner, [frame['tip_extra']] + head_specs))
        elif layer == 'scarf':
            inner = _frag(_read('scarf'))
            layers.append(_chain(inner, head_specs))
        elif layer == 'paw-left':
            layers.append(_chain(_frag(_read('paw-left')), [frame['pawL']]))
        elif layer == 'paw-right':
            layers.append(_chain(_frag(_read('paw-right')), [frame['pawR']]))
        elif layer == 'ear-left':
            layers.append(_chain(_frag(_read('ear-left')), [frame['earL']] + head_specs))
        elif layer == 'ear-right':
            layers.append(_chain(_frag(_read('ear-right')), [frame['earR']] + head_specs))
        elif layer == 'tail':
            layers.append(_chain(_frag(_read('tail')), [frame['tail']]))
        elif layer == 'torso':
            layers.append(_chain(_frag(_read('torso')), [frame['torso']]))
        else:
            layers.append(_frag(_read(layer)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{scale_w}" height="{scale_h}" '
            f'viewBox="0 0 {W} {H}">' + ''.join(layers) + '</svg>')


def align_svg(frame, prop):
    """One pose with a prop placed exactly where Pet.qml places it:
    x = body.x + body.width*0.72, bottom-aligned, 57% of body width."""
    import pose_frames as pf
    box_w, box_h = W * 0.57, W * 0.57 * 0.9
    px, py = W * 0.72, H - box_h + 2
    prop_svg = _frag(_read_prop(prop))
    prop_scale = min(box_w / 80.0, box_h / 72.0)
    prop_g = (f'<g transform="translate({_f(px)},{_f(py)}) scale({_f(prop_scale)})">'
              + prop_svg + '</g>')
    body = pose_svg(frame)
    inner = body.split('>', 1)[1].rsplit('</svg>', 1)[0]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="232" height="148" '
            f'viewBox="-2 -2 232 148">' + inner + prop_g + '</svg>')


def _read_prop(name):
    return (IMAGES / ('prop-' + name + '.svg')).read_text(encoding='utf-8')


def preview():
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    import pose_frames as pf
    cells = []
    for f in pf.FRAMES:
        cells.append(f'<figure><div class="checker">{pose_svg(f)}</div>'
                     f'<figcaption>{f["name"]} · face “{f["face"]}”</figcaption></figure>')
    small = []
    for f in pf.FRAMES:
        small.append(f'<figure><div class="checker tiny">{pose_svg(f)}</div>'
                     f'<figcaption>{f["name"]} · 96px</figcaption></figure>')
    enlarge = []
    for f in (pf.FRAMES[0], pf.FRAMES[2]):
        enlarge.append(f'<figure><div class="checker big">{pose_svg(f, 320, 288)}</div>'
                       f'<figcaption>{f["name"]} · enlarged</figcaption></figure>')
    sits = next(f for f in pf.FRAMES if f['name'] == 'Sitting')
    aligns = []
    for prop in ('fish', 'tea', 'headphones'):
        aligns.append(f'<figure><div class="checker wide">{align_svg(sits, prop)}</div>'
                      f'<figcaption>Sitting + {prop} prop (Pet.qml placement)</figcaption></figure>')
    html = f"""<!doctype html>
<!-- Miso development preview (not shipped with the app). Generated by tools/build_rig.py -->
<html lang="en"><head><meta charset="utf-8"><title>Miso — pose preview (dev only)</title>
<style>
 body {{ background:#1e1e2e; color:#cdd6f4; font:14px/1.5 system-ui; margin:24px; }}
 h1 {{ font-size:20px; }} h2 {{ font-size:15px; margin-top:28px; }}
 .row {{ display:flex; flex-wrap:wrap; gap:16px; }}
 figure {{ margin:0; }}
 .checker {{ width:160px; height:144px; background:
   repeating-conic-gradient(#313244 0 25%, #11111b 0 50%) 0 0 / 16px 16px;
   border:1px solid #45475a; border-radius:8px; overflow:hidden; }}
 .checker svg {{ display:block; }}
 .tiny {{ width:96px; height:86px; }} .tiny svg {{ width:96px; height:86px; }}
 .big {{ width:320px; height:288px; }}
 .wide {{ width:232px; height:148px; }}
 figcaption {{ color:#a6adc8; font-size:12px; margin-top:6px; }}
</style></head><body>
<h1>Miso pose preview — dev only, not part of the app</h1>
<p>Static frames using the exact transforms from <code>MisoRig.qml</code> via
<code>tools/pose_frames.py</code> (walking at phase .25, dancing at phase .375).
Regenerate with <code>python3 tools/build_rig.py</code>.</p>
<div class="row">{''.join(cells)}</div>
<h2>Small-scale readability check (as Miso looks at “Small” size)</h2>
<div class="row">{''.join(small)}</div>
<h2>Enlarged check</h2>
<div class="row">{''.join(enlarge)}</div>
<h2>Prop alignment with the upgraded rig</h2>
<div class="row">{''.join(aligns)}</div>
</body></html>
"""
    PREVIEWS.mkdir(exist_ok=True)
    (PREVIEWS / 'preview.html').write_text(html, encoding='utf-8')


if __name__ == '__main__':
    import sys
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == '--candidates':
        for name, path in candidates().items():
            print(f'{name}: {path}')
        raise SystemExit(0)
    if arg is not None:
        set_style(arg)
    generate()
    candidates()
    preview()
    print(f'rig layers, pose masters and dev preview regenerated (visual style: {STYLE_NAME})')
