// Rule checks for Elephant Gun. Run with: node elephant-gun/test.js
// The page keeps the shells in a private field (#gun). Only for these tests, that name
// is changed to _gun so the shells can be set and read here.
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const part = id => html.match(new RegExp(`<script id="${id}">([\\s\\S]*?)</script>`))[1];
const {Game, Brain, decide, CAST, ITEM_KEYS, hears, price, priceOf} = new Function(
  part('engine').replace(/#gun\b/g, '_gun') + part('ai') + 'return {Game,Brain,decide,CAST,ITEM_KEYS,hears,priceOf, price:c=>{PRICE_MODE=c}}')();
const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 2 ** 32; };
const L = true, B = false;
function setup({hp = [6,6,6,6], gun = [L,B,L,B], cur = 0, seed = 1} = {}) {
  const g = new Game(seeded(seed)); g.start(); g._gun = [...gun]; g.cur = cur;
  g.players.forEach((p, i) => { p.hp = hp[i]; p.items = ITEM_KEYS.flatMap(k => [k, k, k, k]); p.alive = hp[i] > 0; }); return g;
}
const use = (item, x) => ({a:'item', item, ...x}), shoot = {a:'shoot'}, self = {a:'self'}, peek = {a:'peek', pos:0};
const hps = g => g.players.map(p => p.hp).join(), has = (ev, t) => ev.some(e => e.t === t);
const bad = (g, x) => { const before = JSON.stringify([g.view(), g._gun]); assert.throws(() => g.act(g.cur, x)); assert.equal(JSON.stringify([g.view(), g._gun]), before); };
price('all');
let n = 0; const test = (name, f) => { f(); n++; console.log('ok   ' + name); };

test('setup: 6 HP, 2 cards each, Player 1 first; loads are 4 to 8 with both kinds', () => {
  const sizes = new Set(), items = new Set();
  for (let s = 0; s < 2000; s++) { const g = new Game(seeded(s)), ev = g.start(), l = ev.find(e => e.t === 'load'), live = g._gun.filter(Boolean).length;
    assert.equal(hps(g), '6,6,6,6'); assert(g.players.every(p => p.items.length === 2)); assert.equal(g.cur, 0);
    assert(g._gun.length >= 4 && g._gun.length <= 8 && live >= 1 && live < g._gun.length); assert.equal(l.live, live); assert.equal(l.blank, g._gun.length - live);
    sizes.add(g._gun.length); g.players.forEach(p => p.items.forEach(i => items.add(i))); }
  assert.equal(sizes.size, 5); assert.equal(items.size, 7);
});
test('turn order is 1, 2, 3, 4 and skips eliminated players', () => {
  const g = setup({gun:[B,B,B,B,B,B], hp:[6,6,0,6]}); const o = []; for (let i = 0; i < 4; i++) { o.push(g.cur); g.act(g.cur, shoot); } assert.deepEqual(o, [0,1,3,0]);
});
test('random shot: live deals 1, blank heals the target 1 up to 6, never the shooter, both end the turn', () => {
  const hit = new Set();
  for (let s = 0; s < 200; s++) { let g = setup({seed:s}); g.act(0, shoot); assert.equal(g.players[0].hp, 6); assert.equal(g.players.reduce((a, p) => a + p.hp, 0), 23); assert.equal(g.cur, 1); hit.add(g.players.findIndex(p => p.hp === 5));
    g = setup({seed:s, gun:[B,L]}); g.act(0, shoot); assert.equal(hps(g), '6,6,6,6'); assert.equal(g.cur, 1);
    g = setup({seed:s, gun:[B,L], hp:[5,4,4,4]}); g.act(0, shoot); assert.equal(g.players[0].hp, 5); assert.equal(g.players.reduce((a, p) => a + p.hp, 0), 18); }
  assert.deepEqual([...hit].sort(), [1,2,3]);
});
test('a blank from an opponent heals at any HP', () => { for (const h of [1,2,3,5]) { const g = setup({hp:[6,h,0,0], gun:[B,L]}); g.act(0, shoot); assert.equal(g.players[1].hp, h + 1); assert.equal(g.cur, 1); } });
test('self shot: live deals 1 and ends the turn; blank heals 1 and continues; HP stops at 6', () => {
  let g = setup(); g.act(0, self); assert.equal(hps(g), '5,6,6,6'); assert.equal(g.cur, 1);
  g = setup({gun:[B,B,L], hp:[5,6,6,6]}); g.act(0, self); assert.equal(g.players[0].hp, 6); assert.equal(g.cur, 0); g.act(0, self); assert.equal(g.players[0].hp, 6); assert.equal(g.cur, 0);
});
test('peek: costs 1 HP, result is private, needs 2 HP, self shot after it still heals', () => {
  const g = setup({gun:[B,L], hp:[2,6,6,6]}); const ev = g.act(0, peek); assert.equal(g.players[0].hp, 1);
  assert(ev.filter(e => e.to === undefined).every(e => !('live' in e))); assert.deepEqual(ev.filter(e => e.t === 'see').map(e => [e.to, e.live]), [[0,B]]);
  bad(g, peek); g.act(0, self); assert.equal(g.players[0].hp, 2); assert.equal(g.cur, 0);
});
test('peek: works on any slot, the slot stays private, and slots outside the gun are refused', () => {
  for (let pos = 0; pos < 4; pos++) { const g = setup({gun:[L,B,B,L]}), ev = g.act(0, {a:'peek', pos}); assert.equal(g.players[0].hp, 5); assert.deepEqual(ev.filter(e => e.t === 'see').map(e => [e.to, e.pos, e.live]), [[0, pos, [L,B,B,L][pos]]]); assert(ev.filter(e => e.to === undefined).every(e => !('pos' in e) && !('live' in e))); }
  for (const pos of [4, -1, .5, undefined]) bad(setup(), {a:'peek', pos});
});
test('a computer player remembers secrets by slot while shells are fired, ejected, flipped and added', () => {
  const g = setup({gun:[B,L,B,L]}), b = new Brain(0, CAST[2].trait, seeded(3)); b.see({t:'load', live:2, blank:2}); const go = (id, x) => g.act(id, x).forEach(e => b.see(e));
  go(0, {a:'peek', pos:2}); assert.equal(b.sure, null); go(0, self); go(0, use('addlive', {pos:1})); go(0, shoot); assert.equal(b.sure, L); go(1, use('flip')); assert.equal(b.sure, B); go(1, use('eject')); assert.equal(b.sure, B); assert.equal(g._gun[0], B);
});
test('info price: only Flip, Eject and Add Live cost HP', () => { price('info'); assert.deepEqual(ITEM_KEYS.filter(priceOf).sort(), ['addlive','eject','flip']); price('all'); assert(ITEM_KEYS.every(priceOf)); price('free'); assert(!ITEM_KEYS.some(priceOf)); price('all'); });
test('cards: cost 1 HP or nothing, need 2 HP when they cost, used up, only from your own hand', () => {
  for (const m of ['all','info','free']) { price(m); for (const k of ITEM_KEYS) { const c = priceOf(k); for (let id = 0; id < 4; id++) { const x = use(k, {target:(id + 1) % 4, pos:0}), n = g => g.players[id].items.filter(i => i === k).length, hp = [6,6,6,6];
    let g = setup({cur:id}); g.act(id, x); assert.equal(g.players[id].hp, 6 - c); assert.equal(n(g), 3); g = setup({cur:id}); g.players[id].items = []; bad(g, x);
    hp[id] = 1; g = setup({cur:id, hp}); if (c) bad(g, x); else { g.act(id, x); assert.equal(g.players[id].hp, 1); } } } }
  price('all'); bad(setup(), use('heal')); assert.throws(() => setup().act(1, use('flip')));
});
test('low HP changes nothing: normal damage, and blanks still heal you', () => {
  for (const h of [1,2,3]) { let g = setup({hp:[h,6,6,6]}); g.act(0, shoot); assert(hps(g).split(',').slice(1).includes('5')); g = setup({hp:[h,6,6,6], gun:[B,L]}); g.act(0, self); assert.equal(g.players[0].hp, h + 1); assert.equal(g.cur, 0); }
});
test('Double: live deals 2; blank deals 2 to the shooter; one per shot', () => {
  const x2 = use('double'); let g = setup(); g.act(0, x2); bad(g, x2); g.act(0, shoot); assert.equal(g.players[0].hp, 5); assert(hps(g).split(',').slice(1).includes('4')); assert.equal(g.damage(), 1);
  g = setup({gun:[B,L], hp:[6,5,0,0]}); g.act(0, x2); g.act(0, shoot); assert.equal(hps(g), '3,6,0,0'); assert.equal(g.cur, 1);
  g = setup({gun:[B,L,B]}); g.act(0, x2); g.act(0, self); assert.equal(g.players[0].hp, 4); assert.equal(g.cur, 0); assert.equal(g.damage(), 1); g.act(0, x2); g.act(0, self); assert.equal(g.players[0].hp, 1); assert.equal(g.cur, 1);
});
test('Double: a blank can knock out the shooter, by either shot, and can end the game', () => {
  for (const h of [2,3]) for (const x of [shoot, self]) { let g = setup({hp:[h,6,6,6], gun:[B,L]}); g.act(0, use('double')); const ev = g.act(0, x); assert(!g.players[0].alive); assert.equal(g.players[0].hp, 0); assert(has(ev, 'out')); assert.equal(g.cur, 1); assert.equal(g.winner, null);
    g = setup({hp:[h,3,0,0], gun:[B,L]}); g.act(0, use('double')); g.act(0, x); assert.equal(g.winner, 1); }
});
test('Shield: all but one guarantees the target; shielding everyone removes all shields', () => {
  for (let s = 0; s < 50; s++) { const g = setup({seed:s}); bad(g, use('shield', {target:0})); g.act(0, use('shield', {target:1})); bad(g, use('shield', {target:1})); g.act(0, use('shield', {target:2})); g.act(0, shoot); assert.equal(hps(g), '4,6,6,5'); assert.equal(g.shields.length, 0); }
  const hit = new Set(); for (let s = 0; s < 100; s++) { const g = setup({seed:s}); let ev; for (const t of [1,2,3]) ev = g.act(0, use('shield', {target:t})); assert(has(ev, 'unshield')); assert.equal(g.shields.length, 0); assert.equal(g.players[0].hp, 3); g.act(0, shoot); hit.add(g.players.findIndex(p => p.hp === 5)); } assert.equal(hit.size, 3);
  const g = setup({hp:[6,6,0,0]}); g.act(0, use('shield', {target:1})); assert.equal(g.shields.length, 0); bad(setup({hp:[6,6,6,0]}), use('shield', {target:3}));
});
test('Shield: survives a blank self shot, because it covers the next shot at an opponent', () => {
  const g = setup({gun:[B,L,L]}); g.act(0, use('shield', {target:1})); g.act(0, use('shield', {target:2})); g.act(0, self); g.act(0, shoot); assert.equal(hps(g), '5,6,6,5');
});
test('Reverse: changes the direction', () => { const g = setup({gun:[B,B,B]}); g.act(0, use('reverse')); g.act(0, shoot); assert.equal(g.cur, 3); g.act(3, shoot); assert.equal(g.cur, 2); });
test('Skip: hits the next player, extra Skips the ones after; three give you another turn', () => {
  const run = k => { const g = setup({gun:[B,B,B,B,B,B]}); while (k--) g.act(0, use('skip')); return g; };
  for (const [k, next] of [[1,2],[2,3],[3,0]]) { const g = run(k); if (k === 3) bad(g, use('skip')); g.act(0, shoot); assert.equal(g.cur, next); assert(g.players.every(p => !p.skip)); }
  const g = run(1); g.act(0, shoot); g.act(2, shoot); g.act(3, shoot); g.act(0, shoot); assert.equal(g.cur, 1);
});
test('Skip then Reverse: the skipped player still loses their own next turn', () => {
  const g = setup({gun:[B,B,B,B,B]}); g.act(0, use('skip')); g.act(0, use('reverse')); const o = []; for (let i = 0; i < 4; i++) { g.act(g.cur, shoot); o.push(g.cur); } assert.deepEqual(o, [3,2,0,3]);
});
test('Flip: changes only the next shell and does not reveal it', () => {
  const g = setup({gun:[B,B,L]}), ev = g.act(0, use('flip')); assert.deepEqual(g._gun, [L,B,L]); assert(ev.every(e => !('live' in e)));
});
test('Eject: removes the next shell, only the user sees it', () => {
  const g = setup({gun:[L,B,L]}), ev = g.act(0, use('eject')); assert.deepEqual(g._gun, [B,L]); assert(ev.filter(e => 'live' in e).every(e => e.to === 0)); assert.equal(g.cur, 0);
});
test('Add Live: any position, and the position stays private', () => {
  for (const [item, c] of [['addlive',L]]) for (let pos = 0; pos < 4; pos++) { const g = setup({gun:[!c,!c,!c]}), ev = g.act(0, use(item, {pos})); assert.equal(g._gun.indexOf(c), pos); assert.equal(g._gun.length, 4); assert(ev.filter(e => e.to === undefined).every(e => !('pos' in e))); }
  const g = setup({gun:[B,B]}); g.act(0, use('addlive', {pos:999})); assert.deepEqual(g._gun, [B,B,L]); assert.equal(g.shellsLeft(), 3);
});
test('reload mid-turn: at once, 2 cards to the living only, turn and effects go on', () => {
  let g = setup({hp:[5,6,6,0], gun:[B]}); g.players.forEach(p => { p.items = p.id ? [] : ['shield']; }); g.act(0, use('shield', {target:1})); let ev = g.act(0, self); assert(has(ev, 'load')); assert.equal(g.cur, 0); assert(g._gun.length >= 4); assert.deepEqual(g.shields, [1]); assert.deepEqual(g.players.map(p => p.items.length), [2,2,2,0]);
  g = setup({gun:[L]}); ev = g.act(0, use('eject')); assert(has(ev, 'load')); assert.equal(g.cur, 0);
  g = setup({gun:[L]}); ev = g.act(0, shoot); assert(has(ev, 'load')); assert.equal(g.cur, 1);
});
test('elimination, and the last player alive wins', () => {
  let g = setup({hp:[6,1,0,0]}); const ev = g.act(0, shoot); assert.equal(g.winner, 0); assert.equal(g.players[1].items.length, 0); assert(has(ev, 'win')); assert.throws(() => g.act(0, shoot));
  g = setup({hp:[1,4,0,0], gun:[L]}); const e2 = g.act(0, self); assert.equal(g.winner, 1); assert(!has(e2, 'load'));
  g = setup({hp:[1,4,4,4]}); g.act(0, self); assert.equal(g.winner, null); assert.equal(g.cur, 1);
});
test('the rules screen covers every rule and card', () => { const t = html.match(/<dialog id="dRules">[\s\S]*?<\/dialog>/)[0]; for (const w of ['Shoot a random opponent.','Shoot yourself.','Peek, costs 1 HP','<h3>Cards</h3>','2 more random cards','id="rItems"','4 to 8 shells','Healing','Elimination']) assert(t.includes(w), w); });
test('the public view never contains the shells', () => { const g = setup(); assert.deepEqual(Object.keys(g.view()).sort(), ['boost','cur','damage','dir','players','shields','winner']); });
test('computer code never names the gun or the Game object', () => { const c = part('ai').replace(/\/\*[\s\S]*?\*\/|\/\/.*/g, ''); assert(!/\bgun\b|\bgame\b|\bGame\b/.test(c)); });
test('in the real page the shells cannot be read from outside', () => { const G = new Function(part('engine') + 'return Game')(); const g = new G(); g.start(); assert(!JSON.stringify(g).includes('gun')); assert.equal(g._gun, undefined); });

test('4500 full computer games, at all three card prices: always legal, always finish, beliefs always fit the real gun', () => {
  for (const c of ['info','all','free']) { price(c); const used = {}, wins = [0,0,0,0]; let acts = 0, most = 0;
  for (let s = 0; s < 1500; s++) {
    const g = new Game(seeded(s)), r = seeded(s + 1e6), br = [0,1,2,3].map(i => new Brain(i, CAST[i].trait || {forget:0, curious:.5, nerve:.3, spite:.5, thrift:.5}, r));
    let k = 0; const feed = ev => { for (const e of ev) { assert(!JSON.stringify(e.s).includes('gun')); br.forEach(b => b.see(e)); } }; feed(g.start());
    while (g.winner === null) {
      const id = g.cur, x = decide(g.view(), br[id]);
      if (s < 500) { const real = g._gun.map(l => l ? 'L' : 'B').join(''); for (const b of br) assert(b.w.has(real), `belief lost the real order in game ${s}`); }
      assert.equal(g.why(id, x), null, JSON.stringify(x)); feed(g.act(id, x)); const key = x.item && x.a === 'item' ? x.item : x.a; used[key] = (used[key] || 0) + 1;
      assert(g.winner !== null || g._gun.length > 0); for (const p of g.players) { assert(p.hp >= 0 && p.hp <= 6); assert.equal(p.alive, p.hp > 0); if (!p.alive) assert.equal(p.items.length, 0); }
      assert(++k < 2000, 'game too long');
    }
    acts += k; most = Math.max(most, k); wins[g.winner]++;
  }
  for (const i of [...ITEM_KEYS, 'peek','shoot','self']) assert(used[i] > 0, 'never used: ' + i);
  console.log(`     card price ${c}: average ${(acts / 1500).toFixed(1)} actions, longest ${most}, wins by seat ${wins}\n     ${JSON.stringify(used)}`); } price('all');
});
test('computer choices do not change when only the hidden order changes', () => {
  for (let s = 0; s < 500; s++) { const mk = gun => { const g = new Game(seeded(s)), b = new Brain(0, CAST[2].trait, seeded(s)); g.start().forEach(e => b.see(e)); if (gun) g._gun.reverse(); return JSON.stringify(decide(g.view(), b)); }; assert.equal(mk(0), mk(1)); }
});
console.log(`\n${n} checks passed`);
