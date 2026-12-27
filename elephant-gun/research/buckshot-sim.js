/* A rules simulator for Buckshot Roulette, used to compare it with Elephant Gun.
   Own code, written from public rule descriptions. No code, art or text from the game.
     node buckshot-sim.js check                              checks the rules
     node buckshot-sim.js <players> <hero> <rivals> <games> <first seed> <options>
   Options (comma separated): items=2 (fixed items per load), oddlive (odd loads have one more live shell)

   ASSUMED, because no source I could read gives them for the 4-player mode:
   2 to 4 charges for everyone, 1 to 5 items per load (both are the Double or Nothing numbers), odd loads
   have one more blank, every item equally likely, the turn moves on normally after a reload, and a
   skipped player cannot be skipped again before they have had a turn. */
const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 2 ** 32; };
const COMMON = ['glass','cigs','beer','saw','phone','inverter','adrenaline'];
const POOL = {2:[...COMMON, 'cuffs', 'medicine'], 4:[...COMMON, 'cuffs', 'remote']};      // cuffs = the Jammer with 4 players
const OPT = {items:0, oddlive:false};
const int = (r, n) => Math.floor(r() * n);

/* gun holds what each shell was when loaded; index 0 is fired next; inv = the next shell has been inverted.
   kn[p][i] is what player p privately knows about shell i. */
function start(n, rng) {
  const max = 2 + int(rng, 3), g = {n, max, hp:Array(n).fill(max), it:Array.from({length:n}, () => []), skip:Array(n).fill(false), cool:Array(n).fill(false),
    dir:1, cur:n === 2 ? 0 : int(rng, n), gun:[], inv:false, saw:false, kn:[], ratio:0, win:-1};
  load(g, rng); return g;
}
const living = g => { let c = 0; for (const h of g.hp) if (h > 0) c++; return c; };
function load(g, rng) {
  const t = 2 + int(rng, 7), live = Math.max(1, OPT.oddlive ? Math.ceil(t / 2) : Math.floor(t / 2));
  const gun = Array.from({length:t}, (_, i) => i < (live === t ? t - 1 : live));
  for (let i = t - 1; i > 0; i--) { const j = int(rng, i + 1); [gun[i], gun[j]] = [gun[j], gun[i]]; }
  g.gun = gun; g.inv = false; g.ratio = gun.filter(Boolean).length / t; g.kn = Array.from({length:g.n}, () => Array(t).fill(undefined));
  const many = OPT.items || 1 + int(rng, 5), pool = POOL[g.n].filter(k => k !== 'remote' || living(g) > 2);
  for (let p = 0; p < g.n; p++) if (g.hp[p] > 0) for (let i = 0; i < many && g.it[p].length < 8; i++) g.it[p].push(pool[int(rng, pool.length)]);
}
const pop = g => { const s = g.gun.shift() !== g.inv; g.inv = false; for (const k of g.kn) k.shift(); return s; };
const next = (g, i) => { do i = (i + g.dir + g.n) % g.n; while (g.hp[i] <= 0); return i; };
function endTurn(g) {
  let i = next(g, g.cur);
  while (g.skip[i]) { g.skip[i] = false; g.cool[i] = true; i = next(g, i); }
  g.cur = i; g.cool[i] = false;
}
const refill = (g, rng) => { if (!g.gun.length) { load(g, rng); return true; } return false; };
function legal(g, x) {
  const me = g.cur, opp = t => t >= 0 && t < g.n && t !== me && g.hp[t] > 0;
  if (x.a === 'shoot') return x.t === me || opp(x.t);
  let k = x.a;
  if (x.from !== undefined) { if (!g.it[me].includes('adrenaline') || x.from === me || k === 'adrenaline' || !g.it[x.from]?.includes(k)) return false; }
  else if (k === 'adrenaline' || !g.it[me].includes(k)) return false;
  if (k === 'cuffs') return opp(x.t) && !g.skip[x.t] && !g.cool[x.t];
  if (k === 'saw') return !g.saw;
  if (k === 'remote') return living(g) > 2;
  return true;
}
function act(g, x, rng) {
  const me = g.cur;
  if (x.a === 'shoot') {
    const live = pop(g), dmg = live ? (g.saw ? 2 : 1) : 0; g.saw = false;
    g.hp[x.t] = Math.max(0, g.hp[x.t] - dmg);
    if (living(g) === 1) { g.win = g.hp.findIndex(h => h > 0); return; }
    const again = x.t === me && !live, fresh = refill(g, rng);
    if (fresh && g.n === 2) { g.skip.fill(false); g.cool.fill(false); g.cur = 0; } else if (!again) endTurn(g);    // one on one: the player always starts a new load
    return;
  }
  const take = (p, k) => g.it[p].splice(g.it[p].indexOf(k), 1);
  if (x.from !== undefined) { take(me, 'adrenaline'); take(x.from, x.a); } else take(me, x.a);
  switch (x.a) {
    case 'glass': g.kn[me][0] = g.gun[0]; break;
    case 'cigs': g.hp[me] = Math.min(g.max, g.hp[me] + 1); break;
    case 'beer': pop(g); if (refill(g, rng) && g.n === 2) g.cur = 0; break;
    case 'saw': g.saw = true; break;
    case 'phone': if (g.gun.length > (g.n === 2 ? 1 : 2)) { const i = 1 + int(rng, g.gun.length - 1); g.kn[me][i] = g.gun[i]; } break;
    case 'inverter': g.inv = !g.inv; break;
    case 'cuffs': g.skip[x.t] = true; break;
    case 'remote': g.dir *= -1; break;
    case 'medicine': g.hp[me] = rng() < .5 ? Math.min(g.max, g.hp[me] + 2) : g.hp[me] - 1; if (g.hp[me] <= 0) { g.hp[me] = 0; if (living(g) === 1) g.win = g.hp.findIndex(h => h > 0); else endTurn(g); } break;
  }
}
/* Chance that the next shell is live, from the public counts and whatever this player knows. */
function chance(g, me, how) {
  let p;
  if (how === 'guess') p = g.ratio;
  else {
    const n = g.gun.length, know = i => how === 'count' ? undefined : how === 'mind' ? g.kn.reduce((a, k) => a ?? k[i], undefined) : g.kn[me][i];
    if (know(0) !== undefined) p = know(0) ? 1 : 0;
    else { let l = 0, u = n; for (let i = 0; i < n; i++) { if (g.gun[i]) l++; const k = know(i); if (k !== undefined) { u--; if (k) l--; } } p = l / u; }
  }
  return g.inv ? 1 - p : p;
}
/* One sensible player. Uses only public facts and chance(). */
function decide(g, how = 'own', nerve = .2) {
  const me = g.cur, it = g.it[me], n = g.gun.length, p = chance(g, me, how), sure = p < .01 || p > .99, opp = []; for (let d = 1; d < g.n; d++) { const i = (me + d) % g.n; if (g.hp[i] > 0) opp.push(i); }     // counted from my own seat, so ties favour no fixed seat
  const get = k => { if (it.includes(k)) return {a:k}; if (it.includes('adrenaline') && k !== 'phone') for (let d = 1; d < g.n; d++) { const i = (me + d) % g.n; if (g.it[i].includes(k)) return {a:k, from:i}; } return null; };
  const threat = i => g.hp[i] * 1 + g.it[i].length * .25, dmg = g.saw ? 2 : 1;
  const best = d => opp.slice().sort((a, b) => (g.hp[b] <= d) - (g.hp[a] <= d) || threat(b) - threat(a))[0];
  let x;
  if (g.hp[me] < g.max && (x = get('cigs'))) return x;
  if (it.includes('medicine') && g.max - g.hp[me] >= 2 && g.hp[me] >= 2) return {a:'medicine'};
  if (!sure && it.includes('phone') && n > 2) return {a:'phone'};
  if (!sure && (x = get('glass'))) return x;
  if (p < .01 && !g.inv && (n === 1 || opp.some(i => g.hp[i] <= dmg)) && (x = get('inverter'))) return x;
  if (!sure && n > 1 && p > .35 && p < .65 && it.includes('beer')) return {a:'beer'};
  if (p <= nerve && !g.saw && (g.hp[me] > 1 || p < .01 || p <= nerve - .15)) return {a:'shoot', t:me};
  const t = best(2);
  if (p >= .7 && !g.saw && g.hp[t] >= 2 && (x = get('saw'))) return x;
  if (n > 1 && (x = get('cuffs'))) { const c = opp.filter(i => !g.skip[i] && !g.cool[i] && !(p > .9 && i === t && g.hp[t] <= dmg)); if (c.length) { let q = next(g, me); return {...x, t:c.includes(q) ? q : c[0]}; } }
  if (g.n > 2 && opp.length > 1 && it.includes('remote')) { const a = next(g, me); g.dir *= -1; const b = next(g, me); g.dir *= -1; if (threat(a) > threat(b)) return {a:'remote'}; }
  return {a:'shoot', t:best(dmg)};
}
function options(g) {
  const me = g.cur, out = [], ts = g.hp.map((h, i) => i).filter(i => i !== me && g.hp[i] > 0), add = (k, from) => { const b = from === undefined ? {a:k} : {a:k, from}; if (k === 'cuffs') ts.forEach(t => out.push({...b, t})); else out.push(b); };
  for (let t = 0; t < g.n; t++) if (g.hp[t] > 0) out.push({a:'shoot', t});
  for (const k of new Set(g.it[me])) if (k !== 'adrenaline') add(k); else for (let i = 0; i < g.n; i++) if (i !== me) for (const s of new Set(g.it[i])) if (!['adrenaline','remote'].includes(s)) add(s, i);
  return out.filter(x => legal(g, x));
}
const copy = g => ({...g, hp:g.hp.slice(), it:g.it.map(a => a.slice()), skip:g.skip.slice(), cool:g.cool.slice(), gun:g.gun.slice(), kn:g.kn.map(a => a.slice())});
/* Planning: play each option out many times against guns that fit what this player knows. */
function plan(g, rng, R) {
  const me = g.cur, base = decide(g), same = x => x.a === base.a && x.t === base.t && x.from === base.from, c = [base, ...options(g).filter(x => !same(x))], sc = c.map(() => 0), sq = c.map(() => 0);
  const free = [], pool = []; g.gun.forEach((s, i) => { if (g.kn[me][i] === undefined) { free.push(i); pool.push(s); } });
  for (let r = 0; r < R; r++) {
    for (let i = pool.length - 1; i > 0; i--) { const j = int(rng, i + 1); [pool[i], pool[j]] = [pool[j], pool[i]]; }
    const sd = int(rng, 1e9); let z0 = 0;
    c.forEach((x, j) => { const h = copy(g), q = seeded(sd); free.forEach((f, i) => h.gun[f] = pool[i]); h.kn = h.kn.map((k, i) => i === me ? k : Array(h.gun.length).fill(undefined));
      act(h, x, q); let n = 0; while (h.win < 0 && h.hp[me] > 0 && n++ < 400) act(h, decide(h), q); const z = h.win === me ? 1 : 0; if (!j) z0 = z; sc[j] += z - z0; sq[j] += (z - z0) ** 2; });
  }
  let b = 0; sc.forEach((s, j) => { if (s > sc[b] && s > 2 * Math.sqrt(sq[j])) b = j; }); return c[b];
}
const NERVE = {timid:.02, bold:.5};
if (process.env.NERVE) { const [a, b] = process.env.NERVE.split(','); NERVE.x = +a; NERVE.y = +b; }
function game(n, types, seed, R = 60, seen) {
  const rng = seeded(seed), g = start(n, rng), own = seeded(seed + 5e6); let k = 0;
  while (g.win < 0 && k++ < 5000) {
    const y = types[g.cur], o = y === 'random' ? options(g) : null;
    const x = o ? o[int(own, o.length)] : y === 'plan' ? plan(g, own, R) : decide(g, y in NERVE ? 'own' : y, NERVE[y] ?? .2);
    if (!legal(g, x)) throw new Error('illegal ' + JSON.stringify(x)); if (seen) seen(g, x); act(g, x, rng);
  }
  return {win:g.win, k};
}
function check() {
  const A = require('assert'), base = o => ({n:4, max:4, hp:[3,3,3,3], it:[[],[],[],[]], skip:Array(4).fill(false), cool:Array(4).fill(false), dir:1, cur:0, gun:[true,false,true,false], inv:false, saw:false, kn:Array.from({length:4}, () => Array(4).fill(undefined)), ratio:.5, win:-1, ...o}), r = seeded(1), all = [...POOL[4]];
  let g = base(); act(g, {a:'shoot', t:2}, r); A.deepEqual(g.hp, [3,3,2,3]); A.equal(g.cur, 1);
  act(g, {a:'shoot', t:1}, r); A.equal(g.cur, 1); A.equal(g.hp[1], 3); act(g, {a:'shoot', t:1}, r); A.equal(g.hp[1], 2); A.equal(g.cur, 2); act(g, {a:'shoot', t:0}, r); A.equal(g.hp[0], 3); A.equal(g.cur, 3); A(g.gun.length >= 2 && g.gun.length <= 8);
  g = base({it:[[...all],[],[],[]]}); act(g, {a:'saw'}, r); A(!legal(g, {a:'saw'})); act(g, {a:'shoot', t:1}, r); A.equal(g.hp[1], 1); A(!g.saw);
  g = base({it:[[...all],[],[],[]]}); act(g, {a:'inverter'}, r); A.equal(chance(g, 0, 'own'), .5); act(g, {a:'shoot', t:0}, r); A.equal(g.hp[0], 3); A.equal(g.cur, 0); A.equal(chance(g, 0, 'own'), 1 / 3);
  g = base({it:[[...all],[],[],[]]}); act(g, {a:'glass'}, r); A.equal(chance(g, 0, 'own'), 1); A.equal(chance(g, 1, 'own'), .5); A.equal(chance(g, 1, 'mind'), 1); act(g, {a:'beer'}, r); A.equal(g.gun.length, 3); A.equal(g.cur, 0);
  g = base({it:[[...all],[],[],[]]}); act(g, {a:'cuffs', t:1}, r); act(g, {a:'remote'}, r); act(g, {a:'shoot', t:2}, r); A.equal(g.cur, 3); act(g, {a:'shoot', t:2}, r); act(g, {a:'shoot', t:3}, r); A.equal(g.cur, 0);
  g = base({it:[[...all],['saw'],[],[]]}); A(legal(g, {a:'saw', from:1})); act(g, {a:'saw', from:1}, r); A(!g.it[0].includes('adrenaline') && g.it[0].includes('saw') && !g.it[1].length); A(!legal(base({it:[[...all],['adrenaline'],[],[]]}), {a:'adrenaline', from:1}));
  g = base({it:[['cigs','cigs'],[],[],[]]}); act(g, {a:'cigs'}, r); act(g, {a:'cigs'}, r); A.equal(g.hp[0], 4);
  g = base({it:[['phone'],[],[],[]]}); act(g, {a:'phone'}, r); A.equal(g.kn[0].filter(x => x !== undefined).length, 1); A.equal(g.kn[0][0], undefined);
  const used = {}; for (const n of [2, 4]) for (let s = 0; s < 3000; s++) { const q = game(n, Array(n).fill(s % 2 ? 'own' : 'random'), s, 0, (g, x) => { used[n + x.a] = 1; A(g.it.every(a => a.length <= 8)); A(g.hp.every(h => h >= 0 && h <= g.max)); }); A(q.win >= 0); }
  for (const n of [2, 4]) for (const k of POOL[n]) if (k !== 'adrenaline') A(used[n + k], n + k); console.log('all rule checks passed, 6000 full games finished');
}
if (process.argv[2] === 'check') check();
else {
  const [n, hero, rival, N, from, opt] = process.argv.slice(2); (opt || '').split(',').forEach(o => { if (o.startsWith('items=')) OPT.items = +o.slice(6); if (o === 'oddlive') OPT.oddlive = true; });
  let w = 0, k = 0; const seats = Array(+n).fill(0); for (let s = +from; s < +from + +N; s++) { const seat = s % n, q = game(+n, Array.from({length:+n}, (_, i) => i === seat ? hero : rival), s, +(process.env.R || 60)); if (q.win === seat) w++; if (q.win >= 0) seats[q.win]++; k += q.k; }
  console.log([n, hero, rival, N, (100 * w / N).toFixed(1), 'moves', (k / N).toFixed(0), 'seats', seats.map(x => (100 * x / N).toFixed(0)).join('/'), opt || ''].join(' '));
}
