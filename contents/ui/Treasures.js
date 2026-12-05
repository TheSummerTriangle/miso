// SPDX-License-Identifier: GPL-3.0-or-later
// Persistent possessions for Miso — pure, dependency-free JavaScript.
// The inventory is stored by the QML Settings layer as a JSON string.
var VERSION = 1;
var MAX_ITEMS = 12;
var CATALOG = [
  {id:"book", name:"Little Blue Book", event:"read", art:"treasures/book.svg"},
  {id:"moonstone", name:"Smooth Moonstone", event:"fish", art:"treasures/moonstone.svg"},
  {id:"rabbit", name:"Tiny Stuffed Rabbit", event:"visitor", art:"treasures/rabbit.svg"},
  {id:"teacup", name:"Miniature Teacup", event:"tea", art:"treasures/teacup.svg"},
  {id:"plant", name:"Small Potted Plant", event:"butterfly", art:"treasures/plant.svg"},
  {id:"pillow", name:"Cozy Pillow", event:"nap", art:"treasures/pillow.svg"}
];

function emptyInventory() { return {version:VERSION, items:[]}; }

function catalogEntry(id) {
  for (var i=0; i<CATALOG.length; i++) {
    if (CATALOG[i].id === id) return CATALOG[i];
  }
  return null;
}

function toStamp(value) {
  var n = typeof value === "number" ? value : parseInt(value, 10);
  if (isNaN(n) || !isFinite(n) || n < 0) return 0;
  return Math.floor(n);
}

function toUses(value) {
  var n = typeof value === "number" ? value : parseInt(value, 10);
  if (isNaN(n) || !isFinite(n) || n <= 0) return 0;
  return Math.floor(n);
}

function normalizeEntry(entry) {
  var record = (entry && typeof entry === "object") ? entry : {};
  var id = (typeof entry === "string") ? entry : record.id;
  return {
    id: id,
    acquiredAt: toStamp(record.acquiredAt),
    favorite: record.favorite === true,
    uses: toUses(record.uses)
  };
}

// Accepts "", null, malformed JSON, a legacy bare id array, or an object with
// an items array. Always returns a normalized VERSION inventory and never throws.
function parse(raw) {
  var inv = emptyInventory();
  if (raw === null || typeof raw === "undefined" || raw === "") return inv;
  var data = raw;
  if (typeof data === "string") {
    try { data = JSON.parse(data); } catch (e) { return inv; }
  }
  if (!data || typeof data !== "object") return inv;
  var list = Array.isArray(data) ? data : (Array.isArray(data.items) ? data.items : []);
  var seen = {};
  for (var i=0; i<list.length && inv.items.length < MAX_ITEMS; i++) {
    var next = normalizeEntry(list[i]);
    if (!next.id || seen[next.id] || !catalogEntry(next.id)) continue;
    seen[next.id] = true;
    inv.items.push(next);
  }
  return inv;
}

function serialize(inv) { return JSON.stringify(parse(inv)); }

// Adds a catalog item exactly once. Returns the resulting inventory, whether it
// was newly acquired, and the serialized form ready for QSettings.
function acquire(raw, id, now) {
  var inv = parse(raw);
  var result = {inventory:inv, acquired:false, serialized:JSON.stringify(inv)};
  if (!catalogEntry(id)) return result;
  for (var i=0; i<inv.items.length; i++) {
    if (inv.items[i].id === id) return result;
  }
  if (inv.items.length >= MAX_ITEMS) return result;
  inv.items.push({id:id, acquiredAt:toStamp(now), favorite:false, uses:0});
  result.acquired = true;
  result.serialized = JSON.stringify(inv);
  return result;
}

function owned(raw) {
  var inv = parse(raw);
  var ids = [];
  for (var i=0; i<inv.items.length; i++) ids.push(inv.items[i].id);
  return ids;
}

function items(raw) {
  var inv = parse(raw);
  var result = [];
  for (var i=0; i<inv.items.length; i++) {
    var stored = inv.items[i];
    var meta = catalogEntry(stored.id);
    if (!meta) continue;
    result.push({
      id: meta.id, name: meta.name, event: meta.event, art: meta.art,
      acquiredAt: stored.acquiredAt, favorite: stored.favorite, uses: stored.uses
    });
  }
  return result;
}

function count(raw) { return parse(raw).items.length; }

function item(id) { return catalogEntry(id); }

function toggleFavorite(raw, id) {
  var inv = parse(raw);
  for (var i=0; i<inv.items.length; i++) {
    if (inv.items[i].id === id) {
      inv.items[i].favorite = !inv.items[i].favorite;
      break;
    }
  }
  return JSON.stringify(inv);
}

function recordUse(raw, id) {
  var inv = parse(raw);
  for (var i=0; i<inv.items.length; i++) {
    if (inv.items[i].id === id) {
      inv.items[i].uses = inv.items[i].uses + 1;
      break;
    }
  }
  return JSON.stringify(inv);
}
