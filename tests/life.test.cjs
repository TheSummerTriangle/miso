const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '..');
const ctx = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root,'contents/ui/Life.js'),'utf8'),ctx);
const image = (name) => fs.existsSync(path.join(root,'contents/images',name+'.svg'));
for (const event of ctx.events) {
  for (const random of [()=>0,()=>0.99]) {
    const sequence = ctx.story(event.id,random);
    assert.ok(sequence.length>=1);
    for (const beat of sequence) {
      assert.ok(beat.seconds>0 && beat.seconds<120);
      assert.ok(image(beat.face));
      assert.ok(!beat.prop || image('prop-'+beat.prop));
      assert.ok(['walk','hop','peek','stretch','rest','sit','curl'].includes(beat.action));
    }
  }
}
for (const direction of ['left','right']) for (const n of [1,2]) assert.ok(image(direction+'-step'+n));
assert.match(ctx.story('fish',()=>0)[3].title,/Caught/);
assert.match(ctx.story('fish',()=>0.99)[3].title,/got away/);
assert.equal(ctx.choose(()=>0,12,'Curious','',100000000,'idle').id,'visitor');
assert.notEqual(ctx.choose(()=>0,12,'Curious','99999999',100000000,'idle').id,'visitor');
assert.equal(ctx.discover('idle,fish','fish'),'idle,fish');
let j='[]';for(let i=0;i<30;i++)j=ctx.appendJournal(j,'event',i);
assert.equal(JSON.parse(j).length,20);
console.log('PASS: all story branches, assets, fishing outcomes, rare cooldown, journal and discoveries');

for (const name of ['idle','blink','curious','happy','sleep','left','right']) assert.ok(image('rig/head-'+name));
for (const name of ['shadow','tail','torso','paw-left','paw-right','scarf','scarf-tip']) assert.ok(image('rig/'+name));
assert.equal(ctx.story('nap',()=>0)[1].action,'curl');
assert.equal(ctx.story('tea',()=>0)[2].action,'sit');
assert.equal(ctx.story('read',()=>0)[1].action,'sit');
console.log('PASS: rig assets and dedicated poses');

// --- v0.6.0: treasure rewards and ownership influence ---------------------
const rewardAt = {
  read: ['book', 1], tea: ['teacup', 2], nap: ['pillow', 1],
  visitor: ['rabbit', 1], butterfly: ['plant', 1]
};
for (const [storyId, [itemId, index]] of Object.entries(rewardAt)) {
  const beats = ctx.story(storyId, () => 0);
  assert.equal(beats[index].reward.id, itemId, storyId + ' reward beat');
  assert.equal(ctx.rewardFor(beats[index], () => 0), itemId, storyId + ' award');
  assert.equal(ctx.rewardFor(beats[index], () => 0.999), null, storyId + ' no award');
  assert.equal(ctx.rewardFor(beats[index], null), null, storyId + ' safe random');
}
const caughtFish = ctx.story('fish', () => 0);
assert.match(caughtFish[3].title, /Caught/);
assert.equal(caughtFish[3].reward.id, 'moonstone');
assert.equal(ctx.rewardFor(caughtFish[3], () => 0), 'moonstone');
const escapedFish = ctx.story('fish', () => 0.99);
assert.match(escapedFish[3].title, /got away/);
assert.ok(!escapedFish.some(b => b.reward), 'escaped fish grants nothing');
for (const storyId of ['box', 'wander', 'idle']) {
  assert.ok(!ctx.story(storyId, () => 0).some(b => b.reward), storyId + ' has no reward');
}
assert.equal(ctx.rewardFor({title:'plain'}, () => 0), null);

function sweepReads(owned) {
  let reads = 0;
  for (let i = 0; i < 200; i++) {
    const v = (i + 0.5) / 200;
    let calls = 0;
    const rnd = () => { calls += 1; return calls === 1 ? 0.5 : v; };
    const event = ctx.choose(rnd, 12, 'Neutral', '', 100000000, 'idle', owned);
    if (event.id === 'read') reads += 1;
  }
  return reads;
}
assert.ok(sweepReads(['book']) > sweepReads([]), 'owning a book makes reading a little more likely');
assert.equal(sweepReads([]), sweepReads(undefined), 'omitted owned matches empty owned');
assert.equal(ctx.choose(() => 0, 12, 'Curious', '', 100000000, 'idle').id, 'visitor',
  'rare visitor behavior preserved without owned');
console.log('PASS: treasure rewards, deterministic outcomes and ownership influence');

// --- v0.8.0: optional awareness context gently nudges selection ----------
function sweep(ac, hour = 12) {
  const counts = {};
  for (let i = 0; i < 400; i++) {
    const v = (i + 0.5) / 400;
    let calls = 0;
    const rnd = () => { calls += 1; return calls === 1 ? 0.5 : v; };
    const ev = ctx.choose(rnd, hour, 'Neutral', '', 100000000, 'idle', undefined, ac);
    counts[ev.id] = (counts[ev.id] || 0) + 1;
  }
  return counts;
}
const neutral = sweep(undefined);
// Unknown or missing context changes nothing at all.
for (const unknown of [null, {}, {timeOfDay: 'unknown', season: 'unknown', mediaStatus: 'unknown', mediaMood: 'unknown'}]) {
  assert.deepEqual(sweep(unknown), neutral, 'unknown context stays neutral');
}
assert.ok(sweep({timeOfDay: 'night'}).nap > neutral.nap, 'night invites a nap');
assert.ok(sweep({timeOfDay: 'night'}).wander < neutral.wander, 'night calms the wanderer');
assert.ok(sweep({season: 'winter'}).tea > neutral.tea, 'winter asks for tea');
assert.ok(sweep({season: 'summer'}).butterfly > neutral.butterfly, 'summer chases butterflies');
assert.ok(sweep({holiday: 'midwinter'}).tea > neutral.tea, 'a holiday lifts the spirits');
assert.ok(sweep({mediaStatus: 'playing'}).idle > neutral.idle, 'music holds her attention');
assert.ok(sweep({mediaMood: 'calm'}).read > neutral.read, 'calm genres suit reading');
assert.ok(sweep({mediaMood: 'lively'}).wander > neutral.wander, 'lively genres invite a walk');
// Gentle by construction: the strongest stacking still leaves Miso herself.
const strong = sweep({timeOfDay: 'evening', season: 'winter', holiday: 'new_year', mediaStatus: 'playing', mediaMood: 'calm'});
for (const id of ['idle', 'wander', 'read', 'tea', 'fish', 'box', 'nap', 'butterfly']) {
  assert.ok((strong[id] || 0) > 0, id + ' must stay available even with full context');
}
assert.ok(strong.tea < neutral.tea * 2.2, 'context never dominates selection');
assert.ok(strong.wander > neutral.wander * 0.4, 'context never suppresses an activity');
assert.equal(ctx.choose(() => 0, 12, 'Neutral', '', 100000000, 'idle', undefined, {season: 'winter'}).id, 'visitor',
  'rare encounters stay context-independent');
console.log('PASS: awareness context is gentle, neutral when unknown and never overrides personality');
