# SPDX-License-Identifier: GPL-3.0-or-later
"""Static rig poses mirroring MisoRig.qml at a chosen phase, for dev previews.

Each frame lists, per layer, the same transforms the QML rig applies
(listed inner-to-outer, exactly as in MisoRig.qml's transform lists):
  translate(x, y), rotate(deg, origin_x, origin_y), scale(sx, sy, ox, oy)
Phases: walking at phase 0.25 (full stride), dancing at phase 0.375, with
the independent tail wag sampled at a mid-swing value.
"""

FRAMES = [
    dict(name='Idle', pose='rest', face='idle',
         tail=[('translate', 0, 0), ('rotate', 0, 105, 109)],
         torso=[],
         pawL=[('translate', 0, 0)], pawR=[('translate', 0, 0)],
         head=[], tip_extra=[]),
    dict(name='Sitting', pose='sit', face='curious',
         tail=[('translate', 0, 2)],
         torso=[],
         pawL=[('translate', 0, 0)], pawR=[('translate', 0, 0)],
         head=[('translate', 0, 8)], tip_extra=[]),
    dict(name='Sleeping', pose='curl', face='sleep',
         tail=[('translate', 0, 6.5), ('rotate', 19, 105, 109)],
         torso=[('scale', 1.15, 0.72, 75, 123.5)],
         pawL=[('translate', 6, 2)], pawR=[('translate', -6, 2)],
         head=[('rotate', -13, 72, 92), ('translate', 0, 20)],
         tip_extra=[('rotate', 15, 95, 101.5)]),
    dict(name='Walking', pose='walk', face='right',
         tail=[('translate', 0, -2.4), ('rotate', 5, 105, 109)],
         torso=[('translate', 0, -2.4)],
         pawL=[('translate', 6, -9.4)], pawR=[('translate', -6, -2.4)],
         head=[('rotate', 3, 72, 92), ('translate', 0, -2.4)],
         tip_extra=[('rotate', 15, 95, 101.5)]),
    dict(name='Dancing', pose='dance', face='happy',
         tail=[('translate', 0, -2.83), ('rotate', 6, 105, 109)],
         torso=[('translate', 0, -2.83)],
         pawL=[('translate', 3.54, -5.66)], pawR=[('translate', -3.54, -2.83)],
         head=[('rotate', 4.24, 72, 92), ('translate', 0, -2.83)],
         tip_extra=[('rotate', 2.4, 95, 101.5)]),
]

# Layer paint order mirrors the MisoRig.qml item order.
LAYER_ORDER = ['shadow', 'tail', 'torso', 'paw-left', 'paw-right',
               'head', 'scarf-tip', 'scarf']
