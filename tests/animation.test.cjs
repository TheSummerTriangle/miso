const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '..');
const src = fs.readFileSync(path.join(root, 'contents/ui/Motion.js'), 'utf8');
const ctx = vm.createContext({});
vm.runInContext(src, ctx);

// Ears must exist as their own rig layers for the ear motion to render.
for (const name of ['shadow', 'tail', 'torso', 'paw-left', 'paw-right', 'scarf', 'scarf-tip',
                    'ear-left', 'ear-right', 'head-idle', 'head-sleep']) {
  assert.ok(fs.existsSync(path.join(root, 'contents/images/rig', name + '.svg')), 'rig layer ' + name);
}

// Motion must stay a pure mirror of simulation state: no hidden randomness of
// its own, so gameplay tests and Life.js never depend on how Miso looks.
assert.ok(!/Math\.random/.test(src), 'Motion.js must not call Math.random directly');

function seeded(values) {
  let i = 0;
  return () => values[i++ % values.length];
}

// --- gait continuity and bounds ----------------------------------------------
const gaitFns = ['stride', 'bodyLift', 'headLift', 'tailSway'];
for (const fn of gaitFns) {
  let prev = ctx[fn](0, true, 1), maxDelta = 0;
  for (let i = 1; i <= 360; i++) {
    const p = i / 360;
    const v = ctx[fn](p, true, 1);
    maxDelta = Math.max(maxDelta, Math.abs(v - prev));
    prev = v;
  }
  assert.ok(maxDelta < 1.0, fn + ' stays continuous per degree of phase');
}
assert.ok(Math.abs(ctx.bodyLift(0, true) - ctx.bodyLift(1, true)) < 1e-9, 'gait loop seam matches');
assert.ok(Math.abs(ctx.stride(0, true) - ctx.stride(1, true)) < 1e-9, 'stride seam matches');

for (let i = 0; i <= 100; i++) {
  const p = i / 100;
  assert.ok(Math.abs(ctx.bodyLift(p, true)) <= 2.2 + 1e-9, 'body lift restrained');
  assert.ok(Math.abs(ctx.pawSwingY(p, true, 1)) <= 6.5 + 1e-9, 'paw lift bounded');
  assert.ok(Math.abs(ctx.pawSwingX(p, true, 1, 1)) <= 5.5 + 1e-9, 'paw reach bounded');
  assert.ok(Math.abs(ctx.tailSway(p, true, 1)) <= 7 + 1e-9, 'tail sway bounded');
  assert.equal(ctx.pawSwingX(p, true, 1, 1), -ctx.pawSwingX(p, true, -1, 1), 'paws swing opposite');
}

// inactive => completely still (reduced motion and settle both go through this)
for (const p of [0, 0.17, 0.5, 0.83, 0.99]) {
  for (const fn of ['stride', 'bodyLift', 'headLift', 'tailSway', 'earGait']) {
    assert.equal(ctx[fn](p, false), 0, fn + ' silent when inactive');
  }
  assert.equal(ctx.scarfTipWalk(p, false, 1), 0, 'scarf still when inactive');
  for (const side of [1, -1]) {
    assert.equal(ctx.pawSwingX(p, false, side, 1), 0, 'paws still when inactive');
    assert.equal(ctx.pawSwingY(p, false, side), 0, 'paw lift still when inactive');
    assert.equal(ctx.danceTap(p, false, side), 0, 'dance tap still when inactive');
  }
  assert.equal(ctx.danceSway(p, false), 0);
  assert.equal(ctx.danceBounce(p, false), 0);
  assert.equal(ctx.danceHeadTilt(p, false), 0);
  assert.equal(ctx.danceTail(p, false), 0);
  assert.equal(ctx.hopJump(p, false), 0);
  assert.equal(ctx.hopCrouch(p, false), 0);
}

// --- hop: crouch before rise, clear rest between hops -------------------------
assert.equal(ctx.hopJump(0.1, true), 0, 'no lift during anticipation');
assert.ok(ctx.hopCrouch(0.16, true) > 3.5, 'crouch peaks before takeoff');
assert.ok(ctx.hopCrouch(0.0, true) < 0.7, 'starts at rest');
assert.ok(ctx.hopCrouch(0.5, true) === 0, 'mid-flight is upright');
assert.equal(ctx.hopJump(0.47, true), -9, 'peak jump height is 9px, restrained');
assert.equal(ctx.hopJump(0.28, true), 0, 'jump starts at rise');
assert.equal(ctx.hopJump(0.66, true), 0, 'landing is at fall');
assert.ok(ctx.hopCrouch(0.74, true) > 1.5, 'landing dip follows the landing');
assert.equal(ctx.hopJump(0.85, true), 0, 'rest before the next hop');
for (let i = 0; i <= 200; i++) {
  const j = ctx.hopJump(i / 200, true), c = ctx.hopCrouch(i / 200, true);
  assert.ok(j >= -9 && j <= 0, 'jump within bounds');
  assert.ok(c >= 0 && c <= 6.5, 'crouch within bounds');
}
// bump wraps so a straddling bump has no seam discontinuity
assert.ok(ctx.bump(0.02, 0.95, 0.1) > 0.15, 'bump straddles the loop seam');
assert.ok(Math.abs(ctx.bump(0.999, 0.95, 0.1) - ctx.bump(0.001, 0.95, 0.1)) < 0.05, 'seam continuous');

// --- dance coordination: secondary parts lag the body -------------------------
// head tilt (-0.1) and tail (-0.12) trail the sway; taps run at 2x the beat.
assert.ok(Math.abs(ctx.danceHeadTilt(0.35, true) - 5) < 1e-9, 'head tilt peaks a tenth-cycle after the body');
assert.ok(Math.abs(ctx.danceTail(0.37, true) - 6) < 1e-9, 'tail lags the body a bit further');
assert.ok(ctx.danceHeadTilt(0.25, true) > 0 && ctx.danceSway(0.25, true) > 0, 'head follows through at the sway peak');
for (let i = 0; i < 4; i++) {
  const p = i / 4;
  assert.ok(Math.abs(ctx.danceTap(p, true, 1)) < 1e-9, 'paws meet at beat boundaries');
}
assert.ok(ctx.danceTap(0.125, true, 1) > 0.9 && ctx.danceTap(0.125, true, -1) === 0, 'taps alternate');

// --- pose targets: distinct, settled, restrained ------------------------------
for (const [fn, expected] of [['headDrop', ['curl', 'sit', 'stretch']], ['bodyDrop', ['curl', 'sit', 'stretch']]]) {
  const rest = ctx[fn]('idle');
  assert.equal(rest, 0, 'idle is the neutral target');
  for (const pose of expected) assert.ok(ctx[fn](pose) > rest, fn + ' differs for ' + pose);
  assert.ok(ctx[fn]('curl') > ctx[fn]('sit'), fn + ': curl settles lower than sit');
}
assert.ok(ctx.torsoSquash('curl') < 1 && ctx.torsoSquash('idle') === 1, 'curl flattens the torso');
assert.ok(ctx.torsoSpread('curl') > 1, 'curl widens the torso');
assert.equal(ctx.pawTuck('curl'), 6); assert.equal(ctx.pawTuck('sit'), 0);
assert.ok(Math.abs(ctx.lean('curl', false, false, 1)) <= 13, 'lean restrained');
assert.ok(ctx.lean('idle', false, true, 1) * ctx.lean('idle', false, true, -1) < 0, 'lean follows direction');
assert.ok(ctx.headDrop('idle', true) > ctx.headDrop('idle', false), 'petting softens the head');
assert.ok(ctx.tailRest('idle', true) > ctx.tailRest('idle', false), 'petting lifts the tail a touch');

// --- breathing ----------------------------------------------------------------
assert.ok(ctx.breathTorsoScale(1) > 1 && ctx.breathTorsoScale(1) < 1.02, 'breath scale subtle');
assert.ok(ctx.breathHeadY(1) < 0 && Math.abs(ctx.breathHeadY(1)) < 2, 'breath head lift subtle');
assert.ok(ctx.breathEar(1) > 0 && ctx.breathEar(1) < 2, 'breath ear lift subtle');

// --- ears ---------------------------------------------------------------------
const l = ctx.earAngle(2, 0.5, 0.3, 0, 0, -1, false);
const r = ctx.earAngle(2, 0.5, 0.3, 0, 0, 1, false);
assert.ok(Math.abs(l + r) < 1e-9, 'ears mirror at rest');
const flickL = ctx.earAngle(0, 0, 0, 1, -1, -1, false);
const flickR = ctx.earAngle(0, 0, 0, 1, -1, 1, false);
assert.ok(flickL > flickR && flickR > 0, 'twitch lands harder on one ear');
assert.ok(Math.abs(ctx.earAngle(0, 0, 0, 1, 0, -1, false)) < 4.6, 'both-sided flick still bounded');
assert.ok(ctx.earAngle(0, 0, 0, 0, 0, 1, true) > ctx.earAngle(0, 0, 0, 0, 0, 1, false), 'petting relaxes ears');

// --- blink and twitch schedulers (injected randomness) ------------------------
for (let i = 0; i < 500; i++) {
  const rnd = () => (i * 2654435761 % 997) / 997;
  const g = ctx.blinkGap(rnd);
  assert.ok(g >= 1400 && g <= ctx.BLINK_GAP_MAX, 'blink gap in range');
  const plan = ctx.blinkPlan(rnd);
  assert.ok(plan.hold >= 120 && plan.hold <= 200, 'blink hold in range');
  assert.ok(plan.doubles === 1 || plan.doubles === 2, 'at most a double blink');
  const t = ctx.sleepTwitchPlan(rnd);
  assert.ok(t.doubles === 1 || t.doubles === 2, 'sleep twitches cap at two');
  assert.ok([-1, 0, 1].includes(t.side), 'twitch targets an ear or both');
}
for (const seed of [0, 0.14, 0.5, 0.99]) {
  const g = ctx.blinkGap(() => seed);
  if (seed < 0.14) assert.equal(g, 1400 + seed * 900, 'quick-cluster gap deterministic');
  else assert.ok(g >= 2400 && g <= 6600, 'regular gap in range');
}
assert.equal(ctx.sleepTwitchGap(() => 0), 7000);
assert.equal(ctx.sleepTwitchGap(() => 1), 22000);
assert.ok(ctx.BLINK_GAP_MIN >= 2400 && ctx.BLINK_GAP_MAX <= 6600, 'blink gaps are irregular but bounded');

console.log('PASS: gait continuity/bounds, inactive silence, hop anticipation ordering, dance lag, pose targets, breathing, ear mirroring, bounded blink and twitch schedulers');
