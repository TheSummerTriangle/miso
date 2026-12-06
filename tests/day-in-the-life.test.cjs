const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const root = path.join(__dirname, '..');
const ctx = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root, 'contents/ui/Life.js'), 'utf8'), ctx);

const image = (name) => fs.existsSync(path.join(root, 'contents/images', name + '.svg'));
const eventIds = ctx.events.map((e) => e.id);
const byId = Object.fromEntries(ctx.events.map((e) => [e.id, e]));

function testCategories() {
  const kinds = new Set(['feline', 'rest', 'hobby', 'rare']);
  for (const event of ctx.events) {
    assert.ok(event.kind && kinds.has(event.kind), `${event.id} has a valid kind`);
    assert.ok(Number.isFinite(event.weight), `${event.id} has a finite weight`);
    if (event.id !== 'visitor') assert.ok(event.weight > 0, `${event.id} participates in ordinary selection`);
  }
  for (const id of ['groom', 'stretch', 'yarn', 'imaginary', 'pounce', 'zoomies']) {
    assert.ok(['feline', 'rare'].includes(byId[id].kind), `${id} is ordinary feline behaviour`);
  }
  assert.equal(byId.doze.kind, 'rest', 'dozing is quiet rest');
  for (const id of ['plant', 'cuddle', 'paint']) {
    assert.equal(byId[id].kind, 'hobby', `${id} is a lifestyle hobby`);
  }
  assert.ok(byId.stargaze.cooldown >= 7200000, 'stargazing is rare enough to feel special');
}

function testStoryStructure() {
  const actions = new Set(['walk', 'hop', 'peek', 'stretch', 'rest', 'sit', 'curl', 'dance', 'groom', 'crouch', 'loaf', 'side']);
  for (const event of ctx.events) {
    for (const random of [() => 0, () => 0.99]) {
      const beats = ctx.story(event.id, random);
      assert.ok(beats.length >= 1, `${event.id} has a sequence`);
      assert.equal(beats[beats.length - 1].prop, '', `${event.id} cleans up props at the end`);
      for (const beat of beats) {
        assert.ok(beat.seconds > 0 && beat.seconds < 120, `${event.id} beat duration`);
        assert.ok(image(beat.face), `${event.id} face exists: ${beat.face}`);
        assert.ok(actions.has(beat.action), `${event.id} action exists: ${beat.action}`);
        assert.ok(!beat.prop || image('prop-' + beat.prop), `${event.id} prop exists: ${beat.prop}`);
      }
    }
  }
  assert.ok(ctx.story('groom', () => 0).some((b) => b.action === 'groom'));
  assert.ok(ctx.story('pounce', () => 0).some((b) => b.action === 'crouch'));
  assert.ok(ctx.story('doze', () => 0).some((b) => b.action === 'loaf'));
  assert.ok(['loaf', 'side', 'curl'].includes(ctx.story('nap', () => 0)[1].action));
  assert.ok(['loaf', 'side', 'curl'].includes(ctx.story('nap', () => 0.99)[1].action));
  assert.ok(ctx.story('zoomies', () => 0).some((b) => b.action === 'crouch' || b.action === 'groom'));
  for (const id of ['yarn', 'plant', 'cuddle', 'stargaze', 'paint']) {
    assert.ok(ctx.story(id, () => 0).some((b) => b.prop), `${id} uses a prop`);
    assert.equal(ctx.story(id, () => 0).at(-1).prop, '', `${id} puts the prop away`);
  }
}

function testHistoryChannel() {
  assert.equal(JSON.stringify(ctx.recentEvents('listen:12,book:20,title:9,nonsense')), JSON.stringify([{ id: 'listen', t: 12 }]));
  let recent = '';
  for (let i = 0; i < 100; i++) recent = ctx.recordRecent(recent, i % 2 ? 'listen' : 'nap', 1000 + i * 1000);
  const stored = ctx.recentEvents(recent);
  assert.ok(stored.length <= 48, 'history stays bounded');
  assert.ok(stored.every((entry) => eventIds.includes(entry.id)), 'history only stores her own activity ids');
  assert.ok(ctx.recentEvents(recent).at(-1).t >= 1000, 'history keeps timestamps');

  let day = '';
  const start = 1000000000000;
  for (let i = 0; i < 40; i++) day = ctx.recordRecent(day, 'listen', start + i * 43200000);
  assert.ok(ctx.recentEvents(day).length <= 4, 'old repeats collapse to a few newest marks');
}

function testCooldownsAndRepetition() {
  const now = 1000000000000;
  assert.ok(ctx.historyFactor({ id: 'listen', cooldown: 3600000 }, [{ id: 'listen', t: now - 60000 }], now) < 0.05,
    'recent headphones are effectively off the menu');
  assert.ok(ctx.historyFactor({ id: 'tea', cooldown: 7200000 }, [{ id: 'tea', t: now - 18000000 }], now) < 1,
    'a same-day activity cools gently');
  assert.ok(ctx.historyFactor({ id: 'read' }, [{ id: 'read', t: now - 86400000 * 2 }], now) === 1,
    'history older than a day does not haunt her forever');
  assert.equal(ctx.bandFactor({ id: 'stargaze' }, 'night'), 1.3);
  assert.equal(ctx.bandFactor({ id: 'stargaze' }, 'afternoon'), 0, 'stargazing waits for night');
  assert.ok(ctx.bandFactor({ id: 'wander' }, 'night') >= 0.7, 'time of day never forbids ordinary life');
}

function rng(seed) {
  let x = seed >>> 0;
  return () => {
    x = (x * 1664525 + 1013904223) >>> 0;
    return x / 4294967296;
  };
}

function simulate(seed, steps = 900, ctxAware = undefined, temperament = 'Neutral') {
  const random = rng(seed);
  const counts = {};
  let recent = '';
  let previous = 'idle';
  let lastRare = '';
  const kinds = { feline: 0, rest: 0, hobby: 0, rare: 0 };
  let maxStreak = 1;
  let current = previous;
  let streak = 1;
  for (let i = 0; i < steps; i++) {
    const now = 1700000000000 + i * 180000;
    const hour = (9 + Math.floor(i / 20)) % 24;
    const ev = ctx.choose(random, hour, temperament, lastRare, now, previous, [], ctxAware, '', recent);
    counts[ev.id] = (counts[ev.id] || 0) + 1;
    kinds[ev.kind] = (kinds[ev.kind] || 0) + 1;
    if (ev.id === 'visitor') lastRare = String(now);
    recent = ctx.recordRecent(recent, ev.id, now);
    if (ev.id === current) streak += 1;
    else {
      current = ev.id;
      streak = 1;
    }
    maxStreak = Math.max(maxStreak, streak);
    previous = ev.id;
  }
  return { counts, kinds, maxStreak, steps };
}

function testDailyBands() {
  const samples = [simulate(17), simulate(101), simulate(4242)];
  for (const sample of samples) {
    const listen = sample.counts.listen || 0;
    const music = (sample.counts.listen || 0) + (sample.counts.dance || 0);
    assert.ok(listen <= sample.steps * 0.05 + 1, `headphones stay occasional (${listen}/${sample.steps})`);
    assert.ok((sample.kinds.feline + sample.kinds.rest) / sample.steps >= 0.58, `quiet cat life dominates (${sample.kinds.feline + sample.kinds.rest}/${sample.steps})`);
    assert.ok(sample.kinds.hobby / sample.steps <= 0.32, `hobbies are a tasteful slice (${sample.kinds.hobby}/${sample.steps})`);
    assert.ok(sample.kinds.rare / sample.steps >= 0.02, `unusual moments still happen (${sample.kinds.rare}/${sample.steps})`);
    assert.ok(Object.keys(sample.counts).length >= 18, 'her day visits many activities');
    assert.ok(sample.maxStreak <= 4, 'she does not loop the same pose forever');
    assert.ok((sample.counts.groom || 0) > 0);
    assert.ok((sample.counts.yarn || 0) > 0);
    assert.ok((sample.counts.plant || 0) > 0);
  }
}

function testMusicRemainsOccasional() {
  const quiet = simulate(7, 400);
  const loud = simulate(7, 400, { mediaStatus: 'playing', mediaMood: 'lively' });
  const quietListen = quiet.counts.listen || 0;
  const loudListen = loud.counts.listen || 0;
  assert.ok(quietListen < 20, 'headphones are rare without music');
  assert.ok(loudListen <= 400 * 0.05 + 1, `headphones stay rare even with continuous music (${loudListen}/400)`);
  assert.ok((loud.counts.dance || 0) + loudListen > (quiet.counts.dance || 0) + quietListen, 'music can invite a musical moment');
  for (const id of ['groom', 'yarn', 'plant', 'nap', 'read']) assert.ok((loud.counts[id] || 0) > 0, `${id} survives music`);
}

function testDeterministicReplay() {
  const a = ctx.choose(() => 0.5, 14, 'Neutral', '', 1000000000, 'idle', [], undefined, '', '');
  const b = ctx.choose(() => 0.5, 14, 'Neutral', '', 1000000000, 'idle', [], undefined, '', '');
  assert.equal(a.id, b.id);
  assert.equal(ctx.story('nap', () => 0.7)[1].action, ctx.story('nap', () => 0.7)[1].action);
}

testCategories();
testStoryStructure();
testHistoryChannel();
testCooldownsAndRepetition();
testDailyBands();
testMusicRemainsOccasional();
testDeterministicReplay();

console.log('PASS: day-in-the-life bands, cooldowns, history, props, music and variety');
