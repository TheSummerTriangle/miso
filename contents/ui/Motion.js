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
// from sitting to curling up blends instead of snapping.
function headDrop(pose, petting) {
    if (petting) return 3;
    switch (pose) {
        case "curl": return 20;
        case "sit": return 8;
        case "stretch": return 15;
        default: return 0;
    }
}
function bodyDrop(pose) {
    switch (pose) {
        case "curl": return 13;
        case "sit": return 4;
        case "stretch": return 9;
        default: return 0;
    }
}
function lean(pose, petting, moving, direction) {
    if (pose === "curl") return -13;
    if (pose === "stretch") return -12;
    if (pose === "peek") return 8;
    if (petting) return -2;
    if (moving) return direction * 3;
    return 0;
}
function torsoSpread(pose) {
    switch (pose) {
        case "curl": return 1.15;
        case "stretch": return 1.12;
        default: return 1;
    }
}
function torsoSquash(pose) {
    switch (pose) {
        case "curl": return 0.72;
        case "stretch": return 0.82;
        default: return 1;
    }
}
function pawTuck(pose) { return pose === "curl" ? 6 : 0; }
function pawTuckY(pose) { return pose === "curl" ? 2 : 0; }
function tailRest(pose, petting) {
    if (pose === "curl") return 19;
    if (petting) return 4;
    return 0;
}
function scarfTipRest(pose) { return pose === "curl" ? 15 : 0; }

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
