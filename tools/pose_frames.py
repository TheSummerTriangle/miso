# SPDX-License-Identifier: GPL-3.0-or-later
"""Static rig poses mirroring MisoRig.qml + Motion.js, for dev previews.

The motion formulas below are a documented Python mirror of
contents/ui/Motion.js and the transform wiring in MisoRig.qml; frames are
computed from those formulas (not transcribed by hand) so previews can not
drift from the table. Ops are listed inner-to-outer, exactly as in a QML
transform list:
  translate(x, y), rotate(deg, origin_x, origin_y), scale(sx, sy, ox, oy)
Independent oscillators (breath, wag) are sampled at mid-swing values.
"""
import math

TAU = math.pi * 2
TAIL_PIVOT = (105, 109)
TORSO_PIVOT = (75, 123.5)
HEAD_PIVOT = (72, 92)
EAR_L_PIVOT = (46, 48)
EAR_R_PIVOT = (98, 48)
TIP_PIVOT = (95, 101.5)


def wave(phase, offset=0.0):
    return math.sin(TAU * (phase + offset))


def arc(phase, offset=0.0):
    return abs(math.sin(TAU * (phase + offset)))


def bump(p, center, width):
    d = p - center
    d -= math.floor(d + 0.5)
    d /= width
    return (math.cos(d * math.pi / 2) ** 2) if abs(d) < 1 else 0.0


def head_drop(pose, petting=False):
    if petting:
        return 3
    return {'curl': 20, 'sit': 8, 'stretch': 15, 'groom': 10,
            'crouch': 3, 'loaf': 6, 'side': 13}.get(pose, 0)


def body_drop(pose):
    return {'curl': 13, 'sit': 4, 'stretch': 9, 'crouch': 5,
            'loaf': 8, 'side': 10}.get(pose, 0)


def lean(pose, petting=False, moving=False, direction=1):
    if pose == 'curl':
        return -13
    if pose == 'stretch':
        return -12
    if pose == 'peek':
        return 8
    if pose == 'groom':
        return 7
    if pose == 'crouch':
        return -5
    if pose == 'side':
        return 14
    if petting:
        return -2
    if moving:
        return direction * 3
    return 0


def torso_spread(pose):
    return {'curl': 1.15, 'stretch': 1.12, 'crouch': 1.06,
            'loaf': 1.1, 'side': 1.22}.get(pose, 1)


def torso_squash(pose):
    return {'curl': 0.72, 'stretch': 0.82, 'crouch': 0.9,
            'loaf': 0.85, 'side': 0.74}.get(pose, 1)


def paw_tuck(pose):
    return {'curl': 6, 'loaf': 4, 'side': -7}.get(pose, 0)


def paw_tuck_y(pose):
    return {'curl': 2, 'loaf': 1}.get(pose, 0)


def tail_rest(pose, petting=False):
    if pose == 'curl':
        return 19
    if pose == 'loaf':
        return 10
    if pose == 'side':
        return -6
    if petting:
        return 4
    return 0


def scarf_rest(pose):
    return {'curl': 15, 'loaf': 8}.get(pose, 0)


def paw_reach(pose, side):
    return 9 if pose == 'groom' and side == 1 else 0.0


def paw_raise(pose, side):
    return 22 if pose == 'groom' and side == 1 else 0.0


def lick_dip(phase, active):
    return (2.5 * bump(phase, 0.22, 0.16) + 2.5 * bump(phase, 0.72, 0.16)) if active else 0.0


def crouch_wiggle(phase, active):
    return wave(phase, 0.25) * 1.3 if active else 0.0


def body_lift(phase, active):
    return -arc(phase) * 2.2 if active else 0.0


def head_lift(phase, active):
    return -arc(phase) * 1.0 if active else 0.0


def paw_swing_x(phase, active, side, direction):
    return wave(phase, 0.05) * 5.5 * side * direction if active else 0.0


def paw_swing_y(phase, active, side):
    return -max(0.0, side * wave(phase, -0.03)) * 6.5 if active else 0.0


def tail_sway(phase, active, direction):
    return -wave(phase) * 7 * direction if active else 0.0


def scarf_walk(phase, active, direction):
    return direction * (8 + 6 * wave(phase, 0.12)) if active else 0.0


def ear_gait(phase, active):
    return wave(phase, 0.12) * 2 if active else 0.0


def dance_sway(phase, active):
    return wave(phase) if active else 0.0


def dance_bounce(phase, active):
    return -arc(phase) * 3.2 if active else 0.0


def dance_tap(phase, active, side):
    return max(0.0, math.sin(TAU * 2 * phase) * side) if active else 0.0


def dance_head(phase, active):
    return wave(phase, -0.1) * 5 if active else 0.0


def dance_tail(phase, active):
    return wave(phase, -0.12) * 6 if active else 0.0


def hop_jump(phase, active):
    if not active:
        return 0.0
    rise, fall = 0.28, 0.66
    if phase <= rise or phase >= fall:
        return 0.0
    return -math.sin(math.pi * (phase - rise) / (fall - rise)) * 9


def hop_crouch(phase, active):
    return 4.5 * bump(phase, 0.16, 0.13) + 2 * bump(phase, 0.74, 0.09) if active else 0.0


def ear_angle(gait, sway, breath, flick, flick_side, sign, petting=False):
    a = gait * sign + sway * 1.6 * sign + breath * sign
    if petting:
        a += sign * 2
    if flick:
        a += flick * 4.5 if (sign == flick_side or flick_side == 0) else flick * 1.2
    return a


def frame(name, pose, face, phase=0.0, walk=False, dance=False, hop=False,
          breath=0.0, wag=0.0, direction=1, petting=False, flick=0.0,
          flick_side=1, groom=False, crouch=False):
    """Compute the QML transform ops for one sampled rig frame."""
    lift = body_lift(phase, walk)
    hlift = head_lift(phase, walk)
    j = hop_jump(phase, hop)
    c = hop_crouch(phase, hop)
    sway = dance_sway(phase, dance)
    bob = dance_bounce(phase, dance)
    air = j + bob
    gx = sway * 2.2
    tap_l = dance_tap(phase, dance, 1)
    tap_r = dance_tap(phase, dance, -1)
    eg = ear_gait(phase, walk) * direction
    ebr = breath * 1.1
    lick = lick_dip(phase, groom)
    wig = crouch_wiggle(phase, crouch)
    drop = head_drop(pose, petting) + c * 0.6
    return dict(
        name=name, pose=pose, face=face,
        tail=[('translate', gx * 0.7, body_drop(pose) * 0.5 + lift + air + breath * 0.4),
              ('rotate', tail_rest(pose, petting) + wag
               + tail_sway(phase, walk, direction) + dance_tail(phase, dance) + flick * 3,
               *TAIL_PIVOT)],
        torso=[('scale', torso_spread(pose),
                torso_squash(pose) * (1 + breath * 0.010) * (1 - c * 0.008), *TORSO_PIVOT),
               ('translate', gx + wig, body_drop(pose) + lift + j + c + bob - breath * 0.8)],
        pawL=[('translate',
               paw_swing_x(phase, walk, 1, direction) + paw_tuck(pose)
               + direction * 3 * sway + direction * 4 * tap_l + paw_reach(pose, 1),
               paw_swing_y(phase, walk, 1) + paw_tuck_y(pose) + air - 3 * tap_l - paw_raise(pose, 1))],
        pawR=[('translate',
               paw_swing_x(phase, walk, -1, direction) - paw_tuck(pose)
               - direction * 3 * sway + direction * 4 * tap_r,
               paw_swing_y(phase, walk, -1) + paw_tuck_y(pose) + air - 3 * tap_r)],
        head=[('rotate', lean(pose, petting, walk, direction)
               + (wave(phase, 0.1) * 1.6 * direction if walk else 0.0)
               + dance_head(phase, dance), *HEAD_PIVOT),
              ('translate', gx * 0.4, drop + hlift + air + lick - breath * 1.5)],
        earL=[('rotate', ear_angle(eg, sway, ebr, flick, flick_side, -1, petting), *EAR_L_PIVOT)],
        earR=[('rotate', ear_angle(eg, sway, ebr, flick, flick_side, 1, petting), *EAR_R_PIVOT)],
        tip_extra=[('rotate', scarf_rest(pose) + wag * 0.4 + breath * 0.6
                    + scarf_walk(phase, walk, direction)
                    + (sway * direction * 5 if dance else 0.0), *TIP_PIVOT)],
    )


FRAMES = [
    frame('Idle', 'rest', 'idle', wag=2),
    frame('Sitting', 'sit', 'curious', wag=3),
    frame('Sleeping', 'curl', 'sleep', breath=1.4),
    frame('Walking', 'walk', 'right', phase=0.25, walk=True, wag=5),
    frame('Walking-2', 'walk', 'right', phase=0.75, walk=True, wag=-4),
    frame('Hop-crouch', 'hop', 'happy', phase=0.16, hop=True, wag=6),
    frame('Hop-air', 'hop', 'happy', phase=0.47, hop=True, wag=9),
    frame('Dancing', 'dance', 'happy', phase=0.375, dance=True, wag=4),
    frame('Petting', 'rest', 'happy', wag=7, petting=True),
    frame('Ear-twitch', 'curl', 'sleep', breath=1.4, flick=1.0, flick_side=1),
    frame('Grooming', 'groom', 'content', phase=0.22, groom=True, wag=3),
    frame('Crouching', 'crouch', 'curious', phase=0.4, crouch=True, wag=-3),
    frame('Loafing', 'loaf', 'sleepy', breath=1.2, wag=0),
    frame('Lounging', 'side', 'sleep', breath=1.4),
]

# Layer paint order mirrors the MisoRig.qml item order (ears ride with and
# under the head, exactly like in the master poses).
LAYER_ORDER = ['shadow', 'tail', 'torso', 'paw-left', 'paw-right',
               'ear-left', 'ear-right', 'head', 'scarf-tip', 'scarf']
