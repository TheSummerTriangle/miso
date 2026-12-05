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
