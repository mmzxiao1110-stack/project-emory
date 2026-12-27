// Rule checks for Elephant Gun. Run with: node elephant-gun/test.js
// The page keeps the shells in a private field (#gun). Only for these tests, that name
// is changed to _gun so the shells can be set and read here.
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const part = id => html.match(new RegExp(`<script id="${id}">([\\s\\S]*?)</script>`))[1];
const {Game, Brain, decide, CAST, ITEM_KEYS, hears} = new Function(
  part('engine').replace(/#gun\b/g, '_gun') + part('ai') + 'return {Game,Brain,decide,CAST,ITEM_KEYS,hears}')();
const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 2 ** 32; };
const L = true, B = false;
function setup({hp = [6,6,6,6], max = [6,6,6,6], items = [[],[],[],[]], gun = [L,B,L,B], cur = 0, seed = 1} = {}) {
  const g = new Game(seeded(seed)); g.start(); g._gun = [...gun]; g.cur = cur;
  g.players.forEach((p, i) => { p.hp = hp[i]; p.max = max[i]; p.items = [...items[i]]; p.alive = hp[i] > 0; }); return g;
}
const use = (item, x) => ({a:'item', item, ...x}), shoot = {a:'shoot'}, self = {a:'self'}, peek = {a:'peek'};
const hps = g => g.players.map(p => p.hp).join(), has = (ev, t) => ev.some(e => e.t === t);
const bad = (g, x) => { const before = JSON.stringify([g.view(), g._gun]); assert.throws(() => g.act(g.cur, x)); assert.equal(JSON.stringify([g.view(), g._gun]), before); };
let n = 0; const test = (name, f) => { f(); n++; console.log('ok   ' + name); };

test('setup: 6 HP, 2 items each, Player 1 first; loads are 4 to 8 with both kinds', () => {
  const sizes = new Set(), items = new Set();
  for (let s = 0; s < 2000; s++) { const g = new Game(seeded(s)), ev = g.start(), l = ev.find(e => e.t === 'load'), live = g._gun.filter(Boolean).length;
    assert.equal(hps(g), '6,6,6,6'); assert(g.players.every(p => p.items.length === 2)); assert.equal(g.cur, 0);
    assert(g._gun.length >= 4 && g._gun.length <= 8 && live >= 1 && live < g._gun.length); assert.equal(l.live, live); assert.equal(l.blank, g._gun.length - live);
    sizes.add(g._gun.length); g.players.forEach(p => p.items.forEach(i => items.add(i))); }
  assert.equal(sizes.size, 5); assert.equal(items.size, 9);
});
test('turn order is 1, 2, 3, 4 and skips eliminated players', () => {
  const g = setup({gun:[B,B,B,B,B,B], hp:[6,6,0,6]}); const o = []; for (let i = 0; i < 4; i++) { o.push(g.cur); g.act(g.cur, shoot); } assert.deepEqual(o, [0,1,3,0]);
});
test('random shot: live deals 1, blank heals the target 1 up to their max, never the shooter, both end the turn', () => {
  const hit = new Set();
  for (let s = 0; s < 200; s++) { let g = setup({seed:s}); g.act(0, shoot); assert.equal(g.players[0].hp, 6); assert.equal(g.players.reduce((a, p) => a + p.hp, 0), 23); assert.equal(g.cur, 1); hit.add(g.players.findIndex(p => p.hp === 5));
    g = setup({seed:s, gun:[B,L]}); g.act(0, shoot); assert.equal(hps(g), '6,6,6,6'); assert.equal(g.cur, 1);
    g = setup({seed:s, gun:[B,L], hp:[5,4,4,4]}); g.act(0, shoot); assert.equal(g.players[0].hp, 5); assert.equal(g.players.reduce((a, p) => a + p.hp, 0), 18);
    g = setup({seed:s, gun:[B,L], hp:[5,4,4,4], max:[6,4,4,4]}); g.act(0, shoot); assert.equal(hps(g), '5,4,4,4'); }
  assert.deepEqual([...hit].sort(), [1,2,3]);
});
test('a blank from an opponent heals in Danger Mode too, and can end it', () => { const g = setup({hp:[6,3,0,0], gun:[B,L]}); assert(g.danger(1)); g.act(0, shoot); assert.equal(g.players[1].hp, 4); assert(!g.danger(1)); const h = setup({hp:[6,1,0,0], gun:[B,L]}); h.act(0, shoot); assert.equal(h.players[1].hp, 2); });
test('self shot: live deals 1 and ends the turn; blank heals 1 and continues; HP stops at 6', () => {
  let g = setup(); g.act(0, self); assert.equal(hps(g), '5,6,6,6'); assert.equal(g.cur, 1);
  g = setup({gun:[B,B,L], hp:[5,6,6,6]}); g.act(0, self); assert.equal(g.players[0].hp, 6); assert.equal(g.cur, 0); g.act(0, self); assert.equal(g.players[0].hp, 6); assert.equal(g.cur, 0);
});
test('peek: costs 2 HP, result is private, needs 3 HP, self shot after it still heals', () => {
  let g = setup({gun:[B,L], hp:[5,6,6,6]}); const ev = g.act(0, peek); assert.equal(g.players[0].hp, 3);
  assert(ev.filter(e => e.to === undefined).every(e => !('live' in e))); assert.deepEqual(ev.filter(e => e.t === 'see').map(e => [e.to, e.live]), [[0,B]]);
  g.act(0, self); assert.equal(g.players[0].hp, 4); assert.equal(g.cur, 0);
  for (const h of [1,2]) bad(setup({hp:[h,6,6,6]}), peek); g = setup({hp:[3,6,6,6]}); g.act(0, peek); assert.equal(g.players[0].hp, 1);
});
test('Danger Mode: starts at 3 HP, doubles all shots, also at yourself', () => {
  for (const [h, left] of [[4,5],[3,4],[2,4],[1,4]]) { const g = setup({hp:[h,6,6,6]}); assert.equal(g.danger(0), h <= 3); g.act(0, shoot); assert(hps(g).split(',').slice(1).includes(String(left))); }
  let g = setup({hp:[3,6,6,6]}); g.act(0, self); assert.equal(g.players[0].hp, 1); g = setup({hp:[2,6,6,6]}); g.act(0, self); assert(!g.players[0].alive);
});
test('Danger Mode: one free steal per turn, usable at once; not above 3 HP', () => {
  let g = setup({hp:[3,6,6,6], items:[[],['skip','flip'],['heal'],[]]}); g.act(0, {a:'steal', target:1, item:'skip'}); assert.deepEqual(g.players[0].items, ['skip']); assert.deepEqual(g.players[1].items, ['flip']); assert.equal(g.players[0].max, 6);
  bad(g, {a:'steal', target:2, item:'heal'}); g.act(0, use('skip')); assert(g.players[1].skip);
  g = setup({hp:[4,6,6,6], items:[[],['flip'],[],[]]}); bad(g, {a:'steal', target:1, item:'flip'});
  g = setup({hp:[2,6,6,6], items:[['heal'],[],[],[]]}); bad(g, {a:'steal', target:0, item:'heal'}); bad(g, {a:'steal', target:1, item:'flip'});
});
test('paid steal: costs 1 max HP, any number of times, HP drops with it, never below 1', () => {
  const g = setup({items:[[],Array(7).fill('flip'),[],[]]}), pay = {a:'steal', target:1, item:'flip', paid:true};
  for (let m = 5; m >= 1; m--) { g.act(0, pay); assert.equal(g.players[0].max, m); assert.equal(g.players[0].hp, m); assert.equal(g.danger(0), m <= 3); }
  bad(g, pay); g.act(0, {a:'steal', target:1, item:'flip'}); assert.equal(g.players[0].items.length, 6); assert.equal(g.players[0].max, 1);
  const h = setup({hp:[4,6,6,6], items:[[],['flip'],[],[]]}); h.act(0, pay); assert.equal(h.players[0].hp, 4); assert.equal(h.players[0].max, 5); bad(h, {...pay, target:0});
});
test('max HP limits every kind of healing', () => {
  const g = setup({hp:[3,3,6,6], max:[3,3,6,6], gun:[B,B,L], items:[['heal'],[],[],[]]}); bad(g, use('heal', {target:0})); bad(g, use('heal', {target:1})); g.act(0, self); assert.equal(g.players[0].hp, 3); assert.equal(g.cur, 0);
});
test('Danger Mode: the steal is available again on the next turn', () => {
  const g = setup({hp:[2,6,6,6], gun:[B,B,B,B,B,B], items:[[],['flip','flip'],[],[]]}); g.act(0, {a:'steal', target:1, item:'flip'}); for (let i = 0; i < 4; i++) g.act(g.cur, shoot); g.act(0, {a:'steal', target:1, item:'flip'}); assert.equal(g.players[0].items.length, 2);
});
test('self healing works at 3 HP but not at 2 or less; another player can always heal you', () => {
  let g = setup({hp:[3,6,6,6], gun:[B,L]}); g.act(0, self); assert.equal(g.players[0].hp, 4);
  g = setup({hp:[3,6,6,6], items:[['heal'],[],[],[]]}); g.act(0, use('heal', {target:0})); assert.equal(g.players[0].hp, 4); assert(!g.danger(0));
  for (const h of [1,2]) { g = setup({hp:[h,6,6,6], gun:[B,L,L], items:[['heal'],['heal'],[],[]]}); bad(g, use('heal', {target:0})); g.act(0, self); assert.equal(g.players[0].hp, h); assert.equal(g.cur, 0); g.cur = 1; g.act(1, use('heal', {target:0})); assert.equal(g.players[0].hp, h + 1); }
});
test('Shield: all but one guarantees the target; shielding everyone removes all shields', () => {
  for (let s = 0; s < 50; s++) { const g = setup({seed:s, items:[['shield','shield','shield'],[],[],[]]}); bad(g, use('shield', {target:0})); g.act(0, use('shield', {target:1})); bad(g, use('shield', {target:1})); g.act(0, use('shield', {target:2})); g.act(0, shoot); assert.equal(hps(g), '6,6,6,5'); assert.equal(g.shields.length, 0); }
  const hit = new Set(); for (let s = 0; s < 100; s++) { const g = setup({seed:s, items:[['shield','shield','shield'],[],[],[]]}); let ev; for (const t of [1,2,3]) ev = g.act(0, use('shield', {target:t})); assert(has(ev, 'unshield')); assert.equal(g.shields.length, 0); g.act(0, shoot); hit.add(g.players.findIndex(p => p.hp === 5)); } assert.equal(hit.size, 3);
  const g = setup({hp:[6,6,0,0], items:[['shield'],[],[],[]]}); g.act(0, use('shield', {target:1})); assert.equal(g.shields.length, 0); bad(setup({hp:[6,6,6,0], items:[['shield'],[],[],[]]}), use('shield', {target:3}));
});
test('Shield: survives a blank self shot, because it covers the next shot at an opponent', () => {
  const g = setup({gun:[B,L,L], items:[['shield','shield'],[],[],[]]}); g.act(0, use('shield', {target:1})); g.act(0, use('shield', {target:2})); g.act(0, self); g.act(0, shoot); assert.equal(hps(g), '6,6,6,5');
});
test('Reverse: changes the direction', () => { const g = setup({gun:[B,B,B], items:[['reverse'],[],[],[]]}); g.act(0, use('reverse')); g.act(0, shoot); assert.equal(g.cur, 3); g.act(3, shoot); assert.equal(g.cur, 2); });
test('Skip: hits the next player, extra Skips the ones after; three give you another turn', () => {
  const run = k => { const g = setup({gun:[B,B,B,B,B,B], items:[Array(4).fill('skip'),[],[],[]]}); while (k--) g.act(0, use('skip')); return g; };
  for (const [k, next] of [[1,2],[2,3],[3,0]]) { const g = run(k); if (k === 3) bad(g, use('skip')); g.act(0, shoot); assert.equal(g.cur, next); assert(g.players.every(p => !p.skip)); }
  const g = run(1); g.act(0, shoot); g.act(2, shoot); g.act(3, shoot); g.act(0, shoot); assert.equal(g.cur, 1);
});
test('Skip then Reverse: the skipped player still loses their own next turn', () => {
  const g = setup({gun:[B,B,B,B,B], items:[['skip','reverse'],[],[],[]]}); g.act(0, use('skip')); g.act(0, use('reverse')); const o = []; for (let i = 0; i < 4; i++) { g.act(g.cur, shoot); o.push(g.cur); } assert.deepEqual(o, [3,2,0,3]);
});
test('Flip: changes only the next shell and does not reveal it', () => {
  const g = setup({gun:[B,B,L], items:[['flip'],[],[],[]]}), ev = g.act(0, use('flip')); assert.deepEqual(g._gun, [L,B,L]); assert(ev.every(e => !('live' in e)));
});
test('Eject: removes the next shell, only the user sees it', () => {
  const g = setup({gun:[L,B,L], items:[['eject'],[],[],[]]}), ev = g.act(0, use('eject')); assert.deepEqual(g._gun, [B,L]); assert(ev.filter(e => 'live' in e).every(e => e.to === 0)); assert.equal(g.cur, 0);
});
test('Reshuffle: same shells, new order', () => {
  const seen = new Set(); for (let s = 0; s < 200; s++) { const g = setup({seed:s, gun:[L,L,B,B], items:[['shuffle'],[],[],[]]}); g.act(0, use('shuffle')); assert.equal(g._gun.filter(Boolean).length, 2); assert.equal(g._gun.length, 4); seen.add(g._gun.join()); } assert.equal(seen.size, 6);
});
test('Add Live and Add Blank: any position, and the position stays private', () => {
  for (const [item, c] of [['addlive',L],['addblank',B]]) for (let pos = 0; pos < 4; pos++) { const g = setup({gun:[!c,!c,!c], items:[[item],[],[],[]]}), ev = g.act(0, use(item, {pos})); assert.equal(g._gun.indexOf(c), pos); assert.equal(g._gun.length, 4); assert(ev.filter(e => e.to === undefined).every(e => !('pos' in e))); }
  const g = setup({gun:[B,B], items:[['addlive'],[],[],[]]}); g.act(0, use('addlive', {pos:999})); assert.deepEqual(g._gun, [B,B,L]);
});
test('Heal: any living player up to 6 HP', () => {
  const g = setup({hp:[4,5,6,0], items:[['heal','heal','heal'],[],[],[]]}); bad(g, use('heal', {target:2})); bad(g, use('heal', {target:3})); g.act(0, use('heal', {target:0})); g.act(0, use('heal', {target:1})); assert.equal(hps(g), '5,6,6,0'); assert.equal(g.players[0].items.length, 1);
});
test('items are used up, and nobody can act out of turn or use items they lack', () => {
  const g = setup({items:[['flip'],['flip'],[],[]]}); assert.throws(() => g.act(1, shoot)); g.act(0, use('flip')); assert.equal(g.players[0].items.length, 0); bad(g, use('flip'));
});
test('reload mid-turn: at once, 2 items to the living only, turn and effects go on', () => {
  let g = setup({hp:[5,6,6,0], gun:[B], items:[['shield'],[],[],[]]}); g.act(0, use('shield', {target:1})); let ev = g.act(0, self); assert(has(ev, 'load')); assert.equal(g.cur, 0); assert(g._gun.length >= 4); assert.deepEqual(g.players.map(p => p.items.length), [2,2,2,0]); assert.deepEqual(g.shields, [1]);
  g = setup({gun:[L], items:[['eject'],[],[],[]]}); ev = g.act(0, use('eject')); assert(has(ev, 'load')); assert.equal(g.cur, 0);
  g = setup({gun:[L]}); ev = g.act(0, shoot); assert(has(ev, 'load')); assert.equal(g.cur, 1);
});
test('elimination removes items, and the last player alive wins', () => {
  let g = setup({hp:[6,1,0,0], items:[[],['heal','flip'],[],[]]}); const ev = g.act(0, shoot); assert.equal(g.winner, 0); assert.equal(g.players[1].items.length, 0); assert(has(ev, 'win')); assert.throws(() => g.act(0, shoot));
  g = setup({hp:[1,4,0,0], gun:[L]}); const e2 = g.act(0, self); assert.equal(g.winner, 1); assert(!has(e2, 'load'));
  g = setup({hp:[1,4,4,4]}); g.act(0, self); assert.equal(g.winner, null); assert.equal(g.cur, 1);
});
test('the public view never contains the shells', () => { const g = setup(); assert.deepEqual(Object.keys(g.view()).sort(), ['cur','damage','dir','players','shields','stole','winner']); });
test('computer code never names the gun or the Game object', () => { const c = part('ai').replace(/\/\*[\s\S]*?\*\/|\/\/.*/g, ''); assert(!/\bgun\b|\bgame\b|\bGame\b/.test(c)); });
test('in the real page the shells cannot be read from outside', () => { const G = new Function(part('engine') + 'return Game')(); const g = new G(); g.start(); assert(!JSON.stringify(g).includes('gun')); assert.equal(g._gun, undefined); });

test('5000 full computer games: always legal, always finish, beliefs always fit the real gun', () => {
  const used = {}, wins = [0,0,0,0]; let acts = 0, most = 0;
  for (let s = 0; s < 5000; s++) {
    const g = new Game(seeded(s)), r = seeded(s + 1e6), br = [0,1,2,3].map(i => new Brain(i, CAST[i].trait || {forget:0, curious:.5, nerve:.3, spite:.5, sly:.5, greed:.5}, r));
    let k = 0; const feed = ev => { for (const e of ev) { assert(!JSON.stringify(e.s).includes('gun')); br.forEach(b => b.see(e)); } }; feed(g.start());
    while (g.winner === null) {
      const id = g.cur, x = decide(g.view(), br[id]), items = g.players.map(p => p.items.length);
      if (s < 1500) { const real = g._gun.map(l => l ? 'L' : 'B').join(''); for (const b of br) assert(b.w.has(real), `belief lost the real order in game ${s}`); }
      assert.equal(g.why(id, x), null, JSON.stringify(x)); feed(g.act(id, x)); const key = x.item && x.a === 'item' ? x.item : x.a; used[key] = (used[key] || 0) + 1; if (x.paid) used.paid = (used.paid || 0) + 1;
      assert(g.winner !== null || g._gun.length > 0); for (const p of g.players) { assert(p.hp >= 0 && p.hp <= p.max && p.max >= 1 && p.max <= 6); assert.equal(p.alive, p.hp > 0); if (!p.alive) assert.equal(p.items.length, 0); }
      assert(++k < 2000, 'game too long');
    }
    acts += k; most = Math.max(most, k); wins[g.winner]++;
  }
  for (const i of [...ITEM_KEYS, 'peek','steal','paid','shoot','self']) assert(used[i] > 0, 'never used: ' + i);
  console.log(`     average ${(acts / 5000).toFixed(1)} actions, longest ${most}, wins by seat ${wins}\n     ${JSON.stringify(used)}`);
});
test('computer choices do not change when only the hidden order changes', () => {
  for (let s = 0; s < 500; s++) { const mk = gun => { const g = new Game(seeded(s)), b = new Brain(0, CAST[2].trait, seeded(s)); g.start().forEach(e => b.see(e)); if (gun) g._gun.reverse(); return JSON.stringify(decide(g.view(), b)); }; assert.equal(mk(0), mk(1)); }
});
console.log(`\n${n} checks passed`);
