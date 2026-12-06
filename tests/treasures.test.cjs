const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '..');
const ctx = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root, 'contents/ui/Treasures.js'), 'utf8'), ctx);

const IDS = ['book', 'moonstone', 'rabbit', 'teacup', 'plant', 'pillow'];
const item = (id) => fs.existsSync(path.join(root, 'contents/images/treasures', id + '.svg'));

// Catalog is stable and complete.
assert.equal(ctx.CATALOG.map((c) => c.id).join(','), IDS.join(','));
for (const entry of ctx.CATALOG) {
  assert.ok(entry.name && entry.event);
  assert.equal(entry.art, 'treasures/' + entry.id + '.svg');
}

// Safe parsing of empty, malformed, legacy and partial data.
assert.equal(ctx.count(''), 0);
assert.equal(ctx.count(null), 0);
assert.equal(ctx.count(undefined), 0);
assert.equal(ctx.count('{not json'), 0);
assert.equal(ctx.count('[]'), 0);
assert.equal(ctx.owned('["book","teacup"]').join(','), 'book,teacup');
assert.equal(ctx.owned('{"items":["book","nope","book",{"id":"pillow"}]}').join(','),
  'book,pillow', 'drops unknown and duplicate ids');
assert.equal(ctx.count('{"version":0,"items":[{"id":"book"}]}'), 1, 'older version loads');

// Bounded collection and normalization.
const many = {version: 1, items: []};
for (let i = 0; i < 20; i++) many.items.push({id: IDS[i % IDS.length]});
assert.equal(ctx.count(JSON.stringify(many)), IDS.length, 'dedupe and cap');
const normalized = ctx.items('{"items":[{"id":"book","acquiredAt":"-3","favorite":1,"uses":"2.9"}]}')[0];
assert.equal(normalized.acquiredAt, 0, 'negative timestamp normalized');
assert.equal(normalized.favorite, false, 'favorite coerced to boolean');
assert.equal(normalized.uses, 2, 'uses floored and non-negative');

// Acquisition is unique, timestamped, and bounded.
let inv = '';
const first = ctx.acquire(inv, 'book', 1700000000000);
assert.equal(first.acquired, true);
assert.equal(first.inventory.items.length, 1);
assert.equal(first.inventory.items[0].acquiredAt, 1700000000000);
assert.equal(first.inventory.items[0].favorite, false);
assert.equal(first.inventory.items[0].uses, 0);
inv = first.serialized;
assert.equal(ctx.acquire(inv, 'book', 1800000000000).acquired, false, 'no duplicates');
assert.equal(ctx.acquire(inv, 'nope', 1800000000000).acquired, false, 'unknown id rejected');
for (const id of IDS.slice(1)) {
  const next = ctx.acquire(inv, id, 1800000000000 + IDS.indexOf(id));
  assert.equal(next.acquired, true, id + ' acquired');
  inv = next.serialized;
}
assert.equal(ctx.count(inv), 6);
assert.equal(ctx.acquire(inv, 'book', 1).acquired, false, 'full collection unchanged');

// Favorites and usage counts persist.
let fav = ctx.toggleFavorite(inv, 'rabbit');
assert.equal(ctx.items(fav).find((i) => i.id === 'rabbit').favorite, true);
assert.equal(ctx.items(ctx.toggleFavorite(fav, 'rabbit')).find((i) => i.id === 'rabbit').favorite, false);
let used = ctx.recordUse(inv, 'teacup');
assert.equal(ctx.items(used).find((i) => i.id === 'teacup').uses, 1);
assert.equal(ctx.count(ctx.recordUse('', 'teacup')), 0, 'recording use without ownership is a no-op');

// Every art asset exists, is lightweight, original and transparent.
for (const id of IDS) {
  const file = path.join(root, 'contents/images/treasures', id + '.svg');
  assert.ok(fs.existsSync(file), id + ' artwork exists');
  const svg = fs.readFileSync(file, 'utf8');
  assert.match(svg, /^<svg[^>]*xmlns="http:\/\/www\.w3\.org\/2000\/svg"/, id + ' is standalone SVG');
  assert.match(svg, /viewBox="0 0 64 64"/, id + ' uses 64x64 viewBox');
  assert.ok(!/<image|<script|@import|href="http|xlink:href="http/.test(svg), id + ' has no external refs');
  assert.ok(Buffer.byteLength(svg) < 4096, id + ' is lightweight');
  assert.ok(!/<rect[^>]*width="64"[^>]*height="64"[^>]*fill="#1e1e2e"/.test(svg), id + ' has a transparent background');
}

// Life.js reward metadata only names catalog items.
const life = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root, 'contents/ui/Life.js'), 'utf8'), life);
for (const event of life.events) {
  for (const beat of life.story(event.id, () => 0)) {
    if (beat.reward) assert.ok(IDS.includes(beat.reward.id), beat.title + ' reward is a catalog item');
  }
}

// Integration contract references.
const pet = fs.readFileSync(path.join(root, 'contents/ui/Pet.qml'), 'utf8');
const companion = fs.readFileSync(path.join(root, 'contents/ui/Companion.qml'), 'utf8');
const panel = fs.readFileSync(path.join(root, 'contents/ui/TreasurePanel.qml'), 'utf8');
const py = fs.readFileSync(path.join(root, 'miso.py'), 'utf8');
assert.match(pet, /import "Treasures\.js" as Treasures/);
assert.match(pet, /Life\.choose\([\s\S]*?owned,\s*ctx,\s*settings\.musicTaste(?:,\s*settings\.recent)?\)/);
assert.match(pet, /Treasures\.acquire\(/);
assert.match(pet, /TreasurePanel\s*\{/);
assert.match(companion, /property string inventory:/);
assert.match(panel, /property string inventory:/);
assert.match(panel, /signal closeRequested\(\)/);
assert.match(panel, /signal favoriteToggled\(string itemId\)/);
assert.match(panel, /"\.\.\/images\/" \+ modelData\.art/);
assert.match(py, /'inventory'/);

console.log('PASS: inventory parsing, bounded unique acquisitions, favorites, usage, artwork and integration contract');
