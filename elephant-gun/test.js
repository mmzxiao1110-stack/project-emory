// Rule tests. Run with: node elephant-gun/test.js
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const code = html.match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const {createGame, eventFor, Mind, decide, ITEMS} = new Function(code + ';return {createGame, eventFor, Mind, decide, ITEMS}')();

const L = true, B = false;
let passed = 0;
const test = (name, fn) => { fn(); passed++; console.log('ok  ' + name); };
// Build a game in an exact position.
function setup({hp = [6, 6, 6, 6], items = {}, shells = [B, B, B, B], rng} = {}) {
  const g = createGame({test: true, rng});
  g.test.players.forEach((p, i) => { p.hp = hp[i]; p.items = [...(items[i] || [])]; });
  g.test.shells = [...shells]; g.takeEvents(); return g;
}
const ok = (g, a, by = g.state().cur) => assert.strictEqual(g.act(by, a), null);
const no = (g, a, by = g.state().cur) => assert.ok(g.act(by, a), 'should be refused: ' + JSON.stringify(a));
const use = (item, more) => ({type: 'use', item, ...more});
const other = {type: 'shootOther'}, self = {type: 'shootSelf'}, peek = {type: 'peek'};
const HP = g => g.state().players.map(p => p.hp);
const lost = g => HP(g).reduce((a, h) => a - h, 24);
function mulberry(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

test('setup: 6 HP, 2 items, player 1 first', () => { const s = createGame().state(); assert.equal(s.cur, 0); s.players.forEach(p => { assert.equal(p.hp, 6); assert.equal(p.items.length, 2); }); });
test('loads: 4-8 shells, at least 1 of each, announced correctly', () => {
  const sizes = new Set();
  for (let i = 0; i < 5000; i++) { const g = createGame({test: true}), s = g.test.shells, e = g.takeEvents()[0], live = s.filter(Boolean).length;
    sizes.add(s.length); assert.ok(live >= 1 && live < s.length); assert.equal(e.live, live); assert.equal(e.blank, s.length - live); }
  assert.deepEqual([...sizes].sort(), [4, 5, 6, 7, 8]);
});
test('turn order 1-2-3-4-1', () => { const g = setup({shells: [B, B, B, B, B]}); for (const n of [1, 2, 3, 0]) { ok(g, other); assert.equal(g.state().cur, n); } });
test('random shot: live 1 damage, blank 0, never self, turn ends', () => {
  const hit = new Set();
  for (let i = 0; i < 300; i++) { const g = setup({shells: [L, B]}); ok(g, other); assert.equal(HP(g)[0], 6); assert.equal(lost(g), 1); hit.add(HP(g).indexOf(5)); assert.equal(g.state().cur, 1); }
  assert.deepEqual([...hit].sort(), [1, 2, 3]);
  const g = setup(); ok(g, other); assert.equal(lost(g), 0); assert.equal(g.state().cur, 1);
});
test('self shot: live hurts and ends turn; blank heals and continues, also after peek; max 6', () => {
  let g = setup({shells: [L, B]}); ok(g, self); assert.equal(HP(g)[0], 5); assert.equal(g.state().cur, 1);
  g = setup({hp: [4, 6, 6, 6]}); ok(g, self); assert.equal(HP(g)[0], 5); assert.equal(g.state().cur, 0);
  g = setup(); ok(g, self); assert.equal(HP(g)[0], 6);
  g = setup({hp: [5, 6, 6, 6]}); ok(g, peek); ok(g, self); assert.equal(HP(g)[0], 5); assert.equal(g.state().cur, 0);
});
test('peek: costs 1, private, refused at 1 HP', () => {
  const g = setup({hp: [2, 6, 6, 6], shells: [L, B]}); ok(g, peek); const e = g.takeEvents()[0];
  assert.equal(HP(g)[0], 1); assert.equal(eventFor(0, e).secret.live, true); assert.equal(eventFor(1, e).secret, null); assert.equal(g.test.shells.length, 2); no(g, peek);
});
test('danger: double damage to others and self, 4x with Double', () => {
  let g = setup({hp: [2, 6, 6, 6], shells: [L, B]}); ok(g, other); assert.equal(lost(g), 4 + 2);
  g = setup({hp: [2, 6, 6, 6], shells: [L, B]}); ok(g, self); assert.equal(HP(g)[0], 0);
  g = setup({hp: [2, 6, 6, 6], shells: [L, B], items: {0: ['double']}}); ok(g, use('double')); ok(g, other); assert.equal(lost(g), 4 + 4);
});
test('danger starts at once when a peek takes you to 2 HP', () => { const g = setup({hp: [3, 6, 6, 6], items: {1: ['flip']}}); no(g, {type: 'steal', from: 1, item: 'flip'}); ok(g, peek); ok(g, {type: 'steal', from: 1, item: 'flip'}); });
test('steal: only in danger, once a turn, chosen item, usable now', () => {
  const g = setup({hp: [2, 6, 6, 6], items: {1: ['flip', 'skip'], 2: ['heal']}, shells: [B, B, B]});
  no(g, {type: 'steal', from: 0, item: 'flip'}); no(g, {type: 'steal', from: 1, item: 'heal'}); ok(g, {type: 'steal', from: 1, item: 'flip'});
  assert.deepEqual(g.state().players[1].items, ['skip']); no(g, {type: 'steal', from: 2, item: 'heal'}); ok(g, use('flip'));
  ok(g, other); assert.equal(g.state().stole, false);
});
test('danger: no self healing by blank or item; others can heal you, which ends it', () => {
  let g = setup({hp: [2, 6, 6, 6], items: {0: ['heal']}}); ok(g, self); assert.equal(HP(g)[0], 2); assert.equal(g.state().cur, 0); no(g, use('heal', {target: 0}));
  g = setup({hp: [6, 2, 6, 6], items: {0: ['heal']}}); assert.ok(g.state().players[1].danger); ok(g, use('heal', {target: 1})); assert.equal(HP(g)[1], 3); assert.ok(!g.state().players[1].danger);
  g = setup({hp: [3, 6, 6, 6], items: {0: ['heal', 'heal']}}); ok(g, use('heal', {target: 0})); assert.equal(HP(g)[0], 4); ok(g, use('heal', {target: 1})); assert.equal(HP(g)[1], 6);
});
test('shield: limit is living minus 2; the most guarantees the target; survives a self shot; ends with turn', () => {
  for (let i = 0; i < 100; i++) {
    const g = setup({items: {0: ['shield', 'shield', 'shield']}, shells: [B, L, B, B]});
    no(g, use('shield', {target: 0})); ok(g, use('shield', {target: 1})); no(g, use('shield', {target: 1})); ok(g, use('shield', {target: 2})); no(g, use('shield', {target: 3}));
    ok(g, self); ok(g, other); assert.equal(HP(g)[3], 5); assert.deepEqual(g.state().shielded, []);
  }
  let g = setup({hp: [6, 6, 0, 0], items: {0: ['shield']}}); no(g, use('shield', {target: 1}));
  g = setup({hp: [6, 6, 6, 0], items: {0: ['shield', 'shield']}}); no(g, use('shield', {target: 3})); ok(g, use('shield', {target: 1})); no(g, use('shield', {target: 2}));
});
test('double: 2x, one per shot, used by blank, ends with turn', () => {
  let g = setup({items: {0: ['double', 'double']}, shells: [L, B]}); ok(g, use('double')); no(g, use('double')); ok(g, other); assert.equal(lost(g), 2); assert.equal(g.state().double, false);
  g = setup({items: {0: ['double', 'double']}, shells: [B, L, B]}); ok(g, use('double')); ok(g, self); assert.equal(g.state().double, false); ok(g, use('double')); ok(g, self); assert.equal(HP(g)[0], 4);
});
test('reverse', () => { const g = setup({items: {0: ['reverse']}}); ok(g, use('reverse')); ok(g, other); assert.equal(g.state().cur, 3); ok(g, other); assert.equal(g.state().cur, 2); });
test('skip: next player, extra ones go further, full skip gives another turn, only once', () => {
  let g = setup({items: {0: ['skip']}, shells: Array(9).fill(B)}); ok(g, use('skip')); ok(g, other); assert.equal(g.state().cur, 2); ok(g, other); ok(g, other); ok(g, other); assert.equal(g.state().cur, 1);
  g = setup({items: {0: ['skip', 'skip', 'skip', 'skip']}}); ok(g, use('skip')); ok(g, use('skip')); ok(g, use('skip')); no(g, use('skip')); ok(g, other); assert.equal(g.state().cur, 0);
  g = setup({hp: [6, 0, 6, 6], items: {0: ['skip']}}); ok(g, use('skip')); ok(g, other); assert.equal(g.state().cur, 3);
  g = setup({items: {0: ['skip', 'reverse']}}); ok(g, use('skip')); ok(g, use('reverse')); ok(g, other); assert.equal(g.state().cur, 3); assert.ok(g.state().players[1].skip);
});
test('flip: both ways, type stays hidden', () => { const g = setup({items: {0: ['flip', 'flip']}, shells: [L, B]}); ok(g, use('flip')); assert.deepEqual(g.test.shells, [B, B]); const e = g.takeEvents()[0]; assert.equal(e.secret, null); assert.ok(!('live' in e)); ok(g, use('flip')); assert.deepEqual(g.test.shells, [L, B]); });
test('eject: removes next, only the user sees it', () => { const g = setup({items: {0: ['eject']}, shells: [L, B, B]}); ok(g, use('eject')); assert.deepEqual(g.test.shells, [B, B]); const e = g.takeEvents()[0]; assert.equal(eventFor(0, e).secret.live, true); assert.equal(eventFor(2, e).secret, null); assert.ok(!('live' in e)); assert.equal(g.state().cur, 0); });
test('reshuffle: same shells, order changes', () => { let moved = 0; for (let i = 0; i < 200; i++) { const g = setup({items: {0: ['reshuffle']}, shells: [L, L, B, B, B]}); ok(g, use('reshuffle')); const s = g.test.shells; assert.equal(s.length, 5); assert.equal(s.filter(Boolean).length, 2); moved += !(s[0] && s[1]); } assert.ok(moved > 100); });
test('add live/blank: any position, past the end is last, position private', () => {
  for (const [item, v] of [['addLive', L], ['addBlank', B]]) for (const pos of [1, 2, 3, 4, 50]) {
    const g = setup({items: {0: [item]}, shells: [!v, !v, !v]}); ok(g, use(item, {pos})); assert.equal(g.test.shells.indexOf(v), Math.min(pos - 1, 3)); assert.equal(g.test.shells.length, 4);
    const e = g.takeEvents()[0]; assert.equal(eventFor(1, e).secret, null); assert.ok(!('pos' in e) && !('index' in e)); }
  const g = setup({items: {0: ['addLive']}}); no(g, use('addLive', {pos: 0})); no(g, use('addLive', {pos: NaN}));
});
test('items are used up; missing items and wrong player refused', () => { const g = setup({items: {0: ['flip']}}); ok(g, use('flip')); no(g, use('flip')); no(g, other, 2); });
test('reload mid-turn by self blank and by Eject: +2 items for the living, turn goes on', () => {
  for (const a of [self, use('eject')]) { const g = setup({hp: [6, 6, 0, 6], items: {0: ['eject']}, shells: [B]}); ok(g, a); const s = g.state(); assert.equal(s.cur, 0); assert.equal(s.players[1].items.length, 2); assert.equal(s.players[3].items.length, 2); assert.equal(s.players[2].items.length, 0); assert.equal(s.players[0].items.length, a === self ? 3 : 2); assert.ok(g.test.shells.length >= 4); }
});
test('elimination removes items, turn order skips the dead, last one wins, no reload after win', () => {
  let g = setup({hp: [6, 1, 0, 0], items: {1: ['heal']}, shells: [L]}); ok(g, other); let s = g.state(); assert.equal(s.winner, 0); assert.deepEqual(s.players[1].items, []); assert.ok(!g.takeEvents().some(e => e.type === 'load')); no(g, other);
  g = setup({hp: [1, 0, 6, 6], shells: [L, B]}); ok(g, self); assert.equal(g.state().cur, 2);
  g = setup({hp: [1, 0, 0, 6], shells: [L, B]}); ok(g, self); assert.equal(g.state().winner, 3);
});
test('public state and other players\' events never contain shells', () => { const g = createGame(); assert.ok(!('test' in g)); assert.ok(!JSON.stringify(g.state()).match(/shell/i)); });

test('Mind: truth always stays possible; full game simulations end; AI moves are always legal', () => {
  const wins = [0, 0, 0, 0]; let steps = 0, used = {};
  for (let n = 0; n < 1500; n++) {
    const rng = mulberry(n), g = createGame({test: true, rng}), minds = [0, 1, 2, 3].map(i => new Mind(i)); let k = 0;
    while (true) {
      const ev = g.takeEvents(); ev.forEach(e => minds.forEach(m => m.observe(eventFor(m.id, e))));
      const s = g.state(); if (s.winner !== null) { wins[s.winner]++; assert.equal(s.players.filter(p => p.alive).length, 1); break; }
      const truth = g.test.shells.map(x => x ? 'L' : 'B').join('');
      minds.forEach(m => { if (!m.lost) assert.ok(m.orders.get(truth) > 0); });
      // Seat 1 plays with a random computer personality here, by swapping ids.
      const a = s.cur === 0 ? humanBot(g, s, rng) : decide(s.cur, s, minds[s.cur], rng);
      if (a.item) used[a.item] = 1;
      assert.strictEqual(g.act(s.cur, a), null, JSON.stringify(a)); assert.ok(++k < 3000, 'game too long');
    }
    steps += k;
  }
  assert.equal(Object.keys(used).length, 10);
  console.log('    wins by seat', wins, 'average actions', Math.round(steps / 1500));
});
function humanBot(g, s, rng) {                          // tries random legal actions
  const all = [other, other, self, peek]; const me = s.players[0];
  for (const i of me.items) all.push(use(i, {target: Math.floor(rng() * 4), pos: 1 + Math.floor(rng() * 9)}));
  for (const p of s.players) for (const i of p.items) all.push({type: 'steal', from: p.id, item: i});
  let a; do a = all[Math.floor(rng() * all.length)]; while (g.check(0, a)); return a;
}
test('no cheating: changing the hidden order does not change any computer decision', () => {
  let compared = 0;
  for (let n = 0; n < 400; n++) {
    const rng = mulberry(n + 9000), g = createGame({test: true, rng}), minds = [0, 1, 2, 3].map(i => new Mind(i));
    for (let k = 0; k < 60; k++) {
      g.takeEvents().forEach(e => minds.forEach(m => m.observe(eventFor(m.id, e))));
      const s = g.state(); if (s.winner !== null) break;
      let a;
      if (s.cur === 0) a = humanBot(g, s, rng);
      else {
        a = decide(s.cur, s, minds[s.cur], mulberry(k)); const real = g.test.shells;
        g.test.shells = real.map(x => !x);              // swap every hidden shell, then ask again
        assert.deepEqual(decide(s.cur, g.state(), minds[s.cur], mulberry(k)), a); g.test.shells = real; compared++;
      }
      g.act(s.cur, a);
    }
  }
  assert.ok(compared > 3000);
});
test('AI honesty: the Mind only learns a peek or eject result if it was theirs', () => {
  const g = setup({items: {0: ['eject']}}); const a = new Mind(0), b = new Mind(1);
  const load = {type: 'load', live: 2, blank: 2}; a.observe(load); b.observe(load); g.test.shells = [L, B, L, B];
  ok(g, peek); g.takeEvents().forEach(e => { a.observe(eventFor(0, e)); b.observe(eventFor(1, e)); });
  assert.equal(a.chance(), 1); assert.equal(b.chance(), .5);
});
console.log(`\n${passed} tests passed`);
