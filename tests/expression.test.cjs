const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '..');
const src = fs.readFileSync(path.join(root, 'contents/ui/Motion.js'), 'utf8');
const ctx = vm.createContext({});
vm.runInContext(src, ctx);

// Personality motion must stay a pure mirror of state: randomness is always
// injected by the caller, never conjured inside Motion.js itself.
assert.ok(!/Math\.random/.test(src), 'Motion.js must not call Math.random directly');

function seeded(values) {
  let i = 0;
  return () => values[i++ % values.length];
}

const NAMES = ['idle', 'content', 'curious', 'playful', 'sleepy', 'affectionate', 'surprised', 'annoyed'];

// --- expression vocabulary ----------------------------------------------------
for (const name of NAMES) {
  assert.ok(ctx.isExpression(name), name + ' is a known expression');
  const spec = ctx.EXPRESSIONS[name];
  assert.ok(spec.blinkGap >= 0.5 && spec.blinkGap <= 1.5, name + ' blink tempo is sane');
  assert.ok(spec.gaze >= 0.3 && spec.gaze <= 1.3, name + ' gaze responsiveness is sane');
  assert.ok(Math.abs(spec.ear) <= 4, name + ' ear posture is restrained');
  assert.ok(ctx.expressionBlinkGap(name) === spec.blinkGap, name + ' blink gap accessor');
}
assert.ok(!ctx.isExpression('sleep'), 'sleeping stays a pose state, not an expression');
for (const name of NAMES) {
  assert.equal(ctx.expressionEar(name, -1), -ctx.expressionEar(name, 1), name + ' ears mirror');
}
assert.equal(ctx.expressionEar('nonexistent', 1), 0, 'unknown expression keeps neutral ears');

// --- temperament influence is bounded gain, not a script ----------------------
for (const temperament of ['Curious', 'Cozy', 'Adventurous', '']) {
  for (const name of NAMES) {
    const gain = ctx.expressionGain(temperament, name);
    assert.ok(gain >= 0.6 && gain <= 1.4, temperament + '/' + name + ' gain is bounded');
  }
}
assert.ok(ctx.expressionGain('Curious', 'curious') > ctx.expressionGain('Curious', 'sleepy'));
assert.ok(ctx.expressionGain('Cozy', 'content') > ctx.expressionGain('Adventurous', 'content'));
assert.equal(ctx.expressionGain('Curious', 'idle'), 1, 'the neutral face is never biased');

// --- slow blinks: comfortable, bounded, three-stage ----------------------------
for (let trial = 0; trial < 50; trial++) {
  const plan = ctx.slowBlinkPlan(Math.random);
  for (const key of ['half', 'hold', 'open']) {
    assert.ok(plan[key] >= 150 && plan[key] <= 450, key + ' stage stays gentle');
  }
}
const chanceIdle = ctx.slowBlinkChance(false, false, 'idle');
const chancePet = ctx.slowBlinkChance(false, true, 'idle');
const chanceContent = ctx.slowBlinkChance(false, false, 'content');
assert.ok(chancePet > chanceIdle && chanceContent > chanceIdle, 'comfort invites slow blinks');
for (const args of [[true, true, 'sleepy'], [true, true, 'content'], [false, false, 'idle']]) {
  assert.ok(ctx.slowBlinkChance(...args) <= 0.7, 'slow blink chance stays a minority event');
}

// --- restrained gaze -----------------------------------------------------------
assert.ok(ctx.gazePlan(seeded([0]), { reduced: true }) === null, 'reduced motion never glances');
assert.ok(ctx.gazePlan(seeded([0]), { sleeping: true }) === null, 'sleeping cats do not glance');
assert.ok(ctx.gazePlan(seeded([0]), { walking: true }) === null, 'walking cats do not glance');
assert.ok(ctx.gazePlan(seeded([1]), { near: false }) === null, 'a missed roll lands no glance');
{
  const plan = ctx.gazePlan(seeded([0, 0.9, 0.5, 0.5]), { near: true, side: 1 });
  assert.ok(plan, 'seeded roll engages a glance');
  assert.ok(plan.target > 0.5 && plan.target <= 1, 'near cursor pulls the glance to its side');
  assert.ok(plan.hold >= 900 && plan.hold <= 2200, 'glances are brief');
  assert.ok(plan.next >= 9000 && plan.next <= 24000, 'glances are spaced by cooldowns');
  assert.ok(ctx.gazePlan(seeded([0.2, 0.5, 0.5, 0.5]), { near: true, side: -1 }).target < 0,
            'a cursor on the left gets a glance to the left');
}
for (let trial = 0; trial < 200; trial++) {
  const plan = ctx.gazePlan(Math.random, { near: false });
  if (plan) {
    assert.ok(Math.abs(plan.target) <= 1, 'gaze never exceeds its bound');
    assert.ok(Math.abs(ctx.gazeTilt(plan.target)) <= 2.2, 'head turn stays under 2.2 degrees');
  }
}
assert.equal(ctx.gazeFace('idle', 0.2), 'idle', 'tiny gaze offsets keep the base face');
assert.equal(ctx.gazeFace('idle', -0.8), 'idle-glL', 'left glance uses the shifted pupils');
assert.equal(ctx.gazeFace('curious', 0.9), 'curious-glR', 'right glance uses the shifted pupils');
assert.equal(ctx.gazeFace('sleepy', 0.9), 'sleepy', 'closed-off expressions do not glance sideways');
assert.equal(ctx.gazeFace('affectionate', -0.9), 'affectionate', 'affection holds its gaze');

// --- microbehaviors: quiet, gated, deterministic per seed ---------------------
for (let trial = 0; trial < 50; trial++) {
  const gap = ctx.microCooldown(Math.random, 1);
  assert.ok(gap >= 20000 && gap <= 95000, 'microbehaviors stay sparse');
}
assert.ok(ctx.microCooldown(seeded([0]), 1.4) < ctx.microCooldown(seeded([0]), 0.7),
          'lively temperaments surface microbehaviors sooner');
{
  const rest = { reduced: false, sleeping: false, menuOpen: false, walking: false,
                 hasProp: false, pose: 'rest', interacting: false, pettedRecently: false,
                 night: false, temperament: 'Curious' };
  assert.ok(ctx.microPlan(seeded([0.3]), rest) === null, 'quiet periods are the default');
  assert.ok(ctx.microPlan(seeded([0.9]), { ...rest, sleeping: true }) === null, 'asleep is left alone');
  assert.ok(ctx.microPlan(seeded([0.9]), { ...rest, menuOpen: true }) === null, 'menus pause personality');
  const kinds = new Set();
  const mulberry = (s) => () => {
    s |= 0; s = s + 0x6D2B79F5 | 0;
    let t = Math.imul(s ^ s >>> 15, 1 | s);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
  for (let seed = 0; seed < 400; seed++) {
    const plan = ctx.microPlan(mulberry(seed), rest);
    if (plan) kinds.add(plan.kind);
  }
  for (const kind of ['tilt', 'flick', 'slowblink', 'stretch', 'daydream']) {
    assert.ok(kinds.has(kind), kind + ' surfaces naturally');
  }
  assert.ok(!kinds.has('nuzzle'), 'no nuzzling out of the blue');
  const withPet = ctx.microPlan(seeded([0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9]), { ...rest, pettedRecently: true });
  assert.ok(withPet, 'a recently petted cat acts on it');
  const a = ctx.microPlan(seeded([0.9, 0.2, 0.5, 0.7, 0.3, 0.6]), rest);
  const b = ctx.microPlan(seeded([0.9, 0.2, 0.5, 0.7, 0.3, 0.6]), rest);
  assert.deepEqual(a, b, 'microbehaviors are deterministic for a given seed');
  if (a) {
    if (a.kind === 'tilt') assert.ok(a.angle >= 5 && a.angle <= 8, 'curious tilts are small');
    if (a.kind === 'stretch') assert.ok(a.ms >= 2800 && a.ms <= 4200, 'stretch holds are unhurried');
    assert.ok(a.side === -1 || a.side === 1, 'behaviors land on one side');
  }
}

// --- artwork backing for every expression and variant --------------------------
const HALF = ['idle', 'curious', 'content', 'playful', 'sleepy', 'surprised', 'annoyed'];
const GAZE = ['idle', 'curious', 'content', 'playful', 'surprised', 'annoyed'];
for (const name of NAMES) {
  assert.ok(fs.existsSync(path.join(root, 'contents/images/rig', 'head-' + name + '.svg')),
            'expression face ' + name);
}
for (const name of HALF) {
  assert.ok(fs.existsSync(path.join(root, 'contents/images/rig', 'head-' + name + '-half.svg')),
            'half-lid blend stage for ' + name);
}
for (const name of GAZE) {
  for (const suffix of ['glL', 'glR']) {
    assert.ok(fs.existsSync(path.join(root, 'contents/images/rig', 'head-' + name + '-' + suffix + '.svg')),
              'gaze variant ' + name + '-' + suffix);
  }
}

console.log('PASS: expression vocabulary, bounded temperament gains, slow blinks, restrained gaze, gated microbehaviors and their artwork all check out');
