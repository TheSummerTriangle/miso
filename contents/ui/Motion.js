// SPDX-License-Identifier: GPL-3.0-or-later
// Pure animation math for Miso's layered rig (MisoRig.qml).
//
// Everything here is a deterministic function of explicit inputs (phase in
// [0,1), pose names, amplitudes) — no timers, no hidden state, no randomness
// of its own. Any visual randomness (blink gaps, sleep twitches) is supplied
// by the caller as an explicit random source, so simulation state and
// deterministic gameplay tests are never touched by how Miso looks.
//
// Units: angles in degrees, offsets in rig canvas pixels (160x144 space).
// Amplitudes are deliberately restrained: Miso is calm, not bouncy.

var TAU = Math.PI * 2;

// Cycle helpers. `wave` is the shared oscillator for gait/sway; the analytic
// `offset` (in cycles) is how secondary parts lag primary motion, which is
// what gives follow-through without per-frame smoothing.
function wave(phase, offset) { return Math.sin(TAU * (phase + (offset || 0))); }
function arc(phase, offset) { return Math.abs(Math.sin(TAU * (phase + (offset || 0)))); }

// A smooth 0→1→0 bump around `center` with half-width `width` (cos² shape).
// The distance is wrapped around the loop seam first, so bumps can straddle
// the seam without leaking back into the cycle from the other side.
function bump(p, center, width) {
    var d = p - center;
    d -= Math.round(d); // shortest wrapped distance, in [-0.5, 0.5]
    d /= width;
    return Math.abs(d) < 1 ? Math.pow(Math.cos(d * Math.PI / 2), 2) : 0;
}

// --- walking gait ------------------------------------------------------------
// One full cycle per phase loop. Paws alternate; the body is highest at pass
// stance (legs together) and dips at full stride; the head stays steadier
// than the torso, which is what reads as coordinated, organic walking.
function stride(phase, active) { return active ? Math.sin(TAU * phase) : 0; }
function bodyLift(phase, active) { return active ? -arc(phase) * 2.2 : 0; }
function headLift(phase, active) { return active ? -arc(phase) * 1.0 : 0; }

// `side` is +1 for the left forepaw, -1 for the right. The paw's reach (x)
// leads its lift (y) by a small phase offset: it extends forward just before
// rising, and plants just after — light anticipation and follow-through.
function pawSwingX(phase, active, side, direction) {
    return active ? wave(phase, 0.05) * 5.5 * side * direction : 0;
}
function pawSwingY(phase, active, side) {
    return active ? -Math.max(0, side * wave(phase, -0.03)) * 6.5 : 0;
}

// The tail base sways opposite the gait (counter-balance), with the free end
// (scarf tip, ears) lagging a further ~10% of the cycle behind.
function tailSway(phase, active, direction) {
    return active ? -wave(phase) * 7 * direction : 0;
}
function scarfTipWalk(phase, active, direction) {
    return active ? direction * (8 + 6 * wave(phase, 0.12)) : 0;
}
function earGait(phase, active) {
    return active ? wave(phase, 0.12) * 2 : 0;
}

// --- dancing -----------------------------------------------------------------
// A two-step: soft weight shift and bounce on the beat, alternating paw taps
// at twice the beat, head and tail following the body with a small analytic
// lag (follow-through) instead of moving in lockstep.
function danceSway(phase, active) { return active ? wave(phase) : 0; }
function danceBounce(phase, active) { return active ? -arc(phase) * 3.2 : 0; }
function danceTap(phase, active, side) {
    if (!active) return 0;
    var t = Math.sin(TAU * 2 * phase) * side;
    return Math.max(0, t);
}
function danceHeadTilt(phase, active) { return active ? wave(phase, -0.1) * 5 : 0; }
function danceTail(phase, active) { return active ? wave(phase, -0.12) * 6 : 0; }

// --- hopping -----------------------------------------------------------------
// Crouch (anticipation) before the rise, a small dip on landing
// (follow-through), and a clear rest between hops instead of a metronomic
// bounce. Scalars in pixels (no per-frame object allocation in QML).
function hopJump(phase, active) {
    if (!active) return 0;
    var rise = 0.28, fall = 0.66;
    if (phase <= rise || phase >= fall) return 0;
    return -Math.sin(Math.PI * (phase - rise) / (fall - rise)) * 9;
}
function hopCrouch(phase, active) {
    return active ? 4.5 * bump(phase, 0.16, 0.13) + 2 * bump(phase, 0.74, 0.09) : 0;
}

// --- pose targets (smoothed in QML via Behavior on these values) -------------
// Each pose has a settled target; the rig eases between them, so switching
// from sitting to curling up blends instead of snapping. The v0.9.4 poses add
// ordinary cat things the layers already support: a grooming sit with one paw
// raised to the face, a stalking crouch, and two more resting positions
// (loaf and flopped-on-her-side) for varied naps.
function headDrop(pose, petting) {
    if (petting) return 3;
    switch (pose) {
        case "curl": return 20;
        case "sit": return 8;
        case "stretch": return 15;
        case "groom": return 10;
        case "crouch": return 3;
        case "loaf": return 6;
        case "side": return 13;
        default: return 0;
    }
}
function bodyDrop(pose) {
    switch (pose) {
        case "curl": return 13;
        case "sit": return 4;
        case "stretch": return 9;
        case "crouch": return 5;
        case "loaf": return 8;
        case "side": return 10;
        default: return 0;
    }
}
function lean(pose, petting, moving, direction) {
    if (pose === "curl") return -13;
    if (pose === "stretch") return -12;
    if (pose === "peek") return 8;
    if (pose === "groom") return 7;
    if (pose === "crouch") return -5;
    if (pose === "side") return 14;
    if (petting) return -2;
    if (moving) return direction * 3;
    return 0;
}
function torsoSpread(pose) {
    switch (pose) {
        case "curl": return 1.15;
        case "stretch": return 1.12;
        case "crouch": return 1.06;
        case "loaf": return 1.1;
        case "side": return 1.22;
        default: return 1;
    }
}
function torsoSquash(pose) {
    switch (pose) {
        case "curl": return 0.72;
        case "stretch": return 0.82;
        case "crouch": return 0.9;
        case "loaf": return 0.85;
        case "side": return 0.74;
        default: return 1;
    }
}
function pawTuck(pose) {
    if (pose === "curl") return 6;
    if (pose === "loaf") return 4;   // paws tucked under the loaf
    if (pose === "side") return -7;  // paws splayed out while flopped
    return 0;
}
function pawTuckY(pose) {
    if (pose === "curl") return 2;
    if (pose === "loaf") return 1;
    return 0;
}
function tailRest(pose, petting) {
    if (pose === "curl") return 19;
    if (pose === "loaf") return 10;  // wrapped around the toes
    if (pose === "side") return -6;  // stretched out along the floor
    if (petting) return 4;
    return 0;
}
function scarfTipRest(pose) {
    if (pose === "curl") return 15;
    if (pose === "loaf") return 8;
    return 0;
}

// --- grooming ----------------------------------------------------------------
// One forepaw (side 1) raises to the face while the other stays planted; a
// small dip of the head marks each lap of the lick. The raised target is a
// smoothed pose value (so it blends in and stays put under reduced motion),
// while the licking oscillation is phase-driven and completely silent when
// not animated.
function pawReach(pose, side) { return pose === "groom" && side === 1 ? 9 : 0; }
function pawRaise(pose, side) { return pose === "groom" && side === 1 ? 22 : 0; }
function lickDip(phase, active) {
    if (!active) return 0;
    return 2.5 * bump(phase, 0.22, 0.16) + 2.5 * bump(phase, 0.72, 0.16);
}

// --- stalking crouch -----------------------------------------------------------
// A tiny weight-shift wiggle while she lines up the pounce — restrained, so
// it reads as coiled readiness rather than a shake.
function crouchWiggle(phase, active) {
    if (!active) return 0;
    return wave(phase, 0.25) * 1.3;
}

// --- breathing ----------------------------------------------------------------
// In settle the amplitude is barely visible; while sleeping it is slower and
// deeper (the amplitude multiplier is passed in as `breath` already scaled
// by the QML driver, so this only maps to pixels).
function breathTorsoY(breath) { return -breath * 0.8; }
function breathTorsoScale(breath) { return 1 + breath * 0.010; }
function breathHeadY(breath) { return -breath * 1.5; }
function breathEar(breath) { return breath * 1.1; }

// --- ears ---------------------------------------------------------------------
// A small analytic lag on gait and dance sway gives the ears their secondary
// motion; `flick` is the sleep-twitch envelope (0..1) from the caller and
// lands on one ear (or softly on both when flickSide is 0). `petting`
// relaxes the ears outward a touch.
function earAngle(gait, sway, breath, flick, flickSide, sign, petting) {
    var a = gait * sign + sway * 1.6 * sign + breath * sign;
    if (petting) a += sign * 2;
    if (flick) a += (sign === flickSide || flickSide === 0) ? flick * 4.5 : flick * 1.2;
    return a;
}

// --- sleep twitches (visual only; random source injected by the caller) ------
function sleepTwitchGap(random) { return 7000 + random() * 15000; }
function sleepTwitchPlan(random) {
    return {
        doubles: random() < 0.3 ? 2 : 1,
        side: random() < 0.45 ? -1 : random() < 0.9 ? 1 : 0
    };
}

// --- blinking (visual only; random source injected by the caller) ------------
// Irregular gaps with occasional short clusters, occasional held blinks and
// roughly one in five blinks arriving as a double blink.
var BLINK_GAP_MIN = 2400, BLINK_GAP_MAX = 6600;
function blinkGap(random) {
    if (random() < 0.14) return 1400 + random() * 900; // a quick second thought
    return BLINK_GAP_MIN + random() * (BLINK_GAP_MAX - BLINK_GAP_MIN);
}
function blinkHold(random) { return 120 + random() * 80; }
function blinkPlan(random) {
    return { hold: blinkHold(random), doubles: random() < 0.22 ? 2 : 1 };
}

// --- expressions --------------------------------------------------------------
// The eight expressions Miso can wear, as pure data: a resting lid depth
// (mirrored by tools/build_rig.py's FACE_FORM), a blink-tempo factor, a gaze
// responsiveness and an ear-posture lean (degrees, outward-positive in
// earAngle's sign convention). Face artwork itself stays in the rig layers.
var EXPRESSIONS = {
    idle:         { blinkGap: 1.00, gaze: 1.0, ear: 0.0 },
    content:      { blinkGap: 1.25, gaze: 0.7, ear: 1.0 },
    curious:      { blinkGap: 0.90, gaze: 1.2, ear: -1.5 },
    playful:      { blinkGap: 0.90, gaze: 1.1, ear: -0.5 },
    sleepy:       { blinkGap: 0.70, gaze: 0.5, ear: 1.5 },
    affectionate: { blinkGap: 1.10, gaze: 0.4, ear: 2.2 },
    surprised:    { blinkGap: 1.30, gaze: 1.3, ear: 2.5 },
    annoyed:      { blinkGap: 1.15, gaze: 0.6, ear: 3.2 }
};
function isExpression(name) { return !!EXPRESSIONS[name]; }
function expressionEar(name, sign) {
    var e = EXPRESSIONS[name] ? EXPRESSIONS[name].ear : 0;
    if (e < -4) e = -4; if (e > 4) e = 4;
    return e * sign;
}
function expressionBlinkGap(name) { return EXPRESSIONS[name] ? EXPRESSIONS[name].blinkGap : 1; }
function expressionGaze(name) { return EXPRESSIONS[name] ? EXPRESSIONS[name].gaze : 1; }

// Personality shapes how often and how strongly each expression surfaces —
// a bounded multiplier, never a script. Same gentle band as Life.js factors.
var TEMPERAMENT_EXPR = {
    Curious:     { curious: 1.3, playful: 1.2, surprised: 1.1, sleepy: 0.7, content: 0.9, affectionate: 0.95 },
    Cozy:        { content: 1.3, affectionate: 1.25, sleepy: 1.25, curious: 0.85, playful: 0.85, surprised: 0.8, annoyed: 0.9 },
    Adventurous: { playful: 1.3, curious: 1.15, surprised: 1.2, sleepy: 0.65, content: 0.85, affectionate: 0.9, annoyed: 1.1 }
};
function expressionGain(temperament, name) {
    var table = TEMPERAMENT_EXPR[temperament];
    var f = table && table[name] ? table[name] : 1;
    if (f < 0.6) f = 0.6; if (f > 1.4) f = 1.4;
    return f;
}

// --- slow blinks (comfortable moments; random source injected) ---------------
// A three-stage lid travel (open -> half -> shut -> open) that reads as a
// gentle affectionate blink, used while petting, nuzzling or zoning out.
var SLOW_HALF_MIN = 170, SLOW_HALF_MAX = 320, SLOW_HOLD_MIN = 230, SLOW_HOLD_MAX = 430, SLOW_OPEN_MIN = 240, SLOW_OPEN_MAX = 420;
function slowBlinkPlan(random) {
    return {
        half: SLOW_HALF_MIN + random() * (SLOW_HALF_MAX - SLOW_HALF_MIN),
        hold: SLOW_HOLD_MIN + random() * (SLOW_HOLD_MAX - SLOW_HOLD_MIN),
        open: SLOW_OPEN_MIN + random() * (SLOW_OPEN_MAX - SLOW_OPEN_MIN)
    };
}
function slowBlinkChance(interacting, pettedRecently, name) {
    var base = 0.12;
    if (interacting) base += 0.2;
    if (pettedRecently) base += 0.25;
    if (name === "content" || name === "affectionate") base += 0.15;
    if (name === "sleepy") base += 0.25;
    return base > 0.7 ? 0.7 : base;
}

// --- restrained gaze ----------------------------------------------------------
// She glances at nearby cursor movement now and then, never tracks it, and
// disengages on her own after a short hold. All bounds live here so the QML
// wiring can't accidentally turn them into a stare.
var GAZE_MAX = 1;
var GAZE_COOLDOWN_MIN = 9000, GAZE_COOLDOWN_MAX = 24000;
var GAZE_HOLD_MIN = 900, GAZE_HOLD_MAX = 2200;
var GAZE_ENGAGE_CHANCE = 0.45;
var GAZE_FACES = { idle: 1, curious: 1, content: 1, playful: 1, surprised: 1, annoyed: 1 };
function gazePlan(random, opts) {
    if (!opts || opts.reduced || opts.sleeping || opts.walking) return null;
    var gain = opts.gain ? opts.gain : 1;
    var chance = GAZE_ENGAGE_CHANCE * (opts.near ? 1.35 : 1) * gain;
    if (chance > 0.7) chance = 0.7;
    if (random() > chance) return null;
    var target;
    if (opts.near && opts.side) target = (opts.side > 0 ? 1 : -1) * (0.5 + random() * 0.5);
    else target = (random() < 0.5 ? -1 : 1) * (0.35 + random() * 0.45);
    if (target > GAZE_MAX) target = GAZE_MAX; if (target < -GAZE_MAX) target = -GAZE_MAX;
    return {
        target: target,
        hold: GAZE_HOLD_MIN + random() * (GAZE_HOLD_MAX - GAZE_HOLD_MIN),
        next: GAZE_COOLDOWN_MIN + random() * (GAZE_COOLDOWN_MAX - GAZE_COOLDOWN_MIN)
    };
}
function gazeTilt(gaze) { return gaze * 2.2; }
function gazeFace(name, gaze) {
    if (!GAZE_FACES[name] || gaze > -0.35 && gaze < 0.35) return name;
    return name + (gaze < 0 ? "-glL" : "-glR");
}

// --- autonomous microbehaviors -------------------------------------------------
// Small, infrequent and gated: quiet periods are the default. Every kind is
// supported by the existing rig (tiltExtra, earTwitch flicks, pose stretch,
// expression lids) — nothing new is animated for them.
var MICRO_COOLDOWN_MIN = 26000, MICRO_COOLDOWN_MAX = 75000;
var MICRO_TILT_MIN = 5, MICRO_TILT_MAX = 8, MICRO_TILT_MS = [1300, 2500];
function microCooldown(random, gain) {
    var g = gain && gain > 0.6 ? gain : 1;
    var ms = MICRO_COOLDOWN_MIN + random() * (MICRO_COOLDOWN_MAX - MICRO_COOLDOWN_MIN);
    ms /= g;
    if (ms < 20000) ms = 20000;
    if (ms > 95000) ms = 95000;
    return ms;
}
function microPlan(random, opts) {
    if (!opts || opts.reduced || opts.sleeping || opts.menuOpen) return null;
    if (random() < 0.4) return null;   // she usually just rests
    var gain = function (name) { return expressionGain(opts.temperament, name); };
    var weights = [
        ["tilt", 10 * gain("curious"), !opts.walking && !opts.hasProp],
        ["flick", 8, !opts.walking],
        ["slowblink", 8 * (opts.interacting ? 1.5 : 1), !opts.walking],
        ["stretch", 6, !opts.walking && !opts.hasProp && opts.pose === "rest"],
        ["daydream", 7 * gain("sleepy") * (opts.night ? 1.4 : 1), !opts.walking && !opts.hasProp && opts.pose !== "stretch"],
        ["nuzzle", opts.pettedRecently ? 12 : 0, !opts.walking]
    ];
    var total = 0, i;
    for (i = 0; i < weights.length; i++) if (weights[i][2]) total += weights[i][1];
    if (total <= 0) return null;
    var r = random() * total, kind = null;
    for (i = 0; i < weights.length; i++) {
        if (!weights[i][2]) continue;
        r -= weights[i][1];
        if (r < 0) { kind = weights[i][0]; break; }
    }
    if (!kind) return null;
    var plan = { kind: kind, ms: 0, side: random() < 0.5 ? -1 : 1, angle: 0 };
    if (kind === "tilt") {
        plan.angle = MICRO_TILT_MIN + random() * (MICRO_TILT_MAX - MICRO_TILT_MIN);
        plan.ms = MICRO_TILT_MS[0] + random() * (MICRO_TILT_MS[1] - MICRO_TILT_MS[0]);
    } else if (kind === "stretch") {
        plan.ms = 2800 + random() * 1400;
    } else if (kind === "daydream") {
        plan.ms = 2600 + random() * 1900;
    } else if (kind === "flick") {
        plan.ms = 0;
    } else if (kind === "nuzzle") {
        plan.ms = 3500 + random() * 2500;
    }
    return plan;
}
