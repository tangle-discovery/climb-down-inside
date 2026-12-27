import { makeEngine } from './state.js';
import { makeMotion } from './motion.js';
import { makeEye } from './eye.js';
import { makeHands } from './hands.js';
import { makeWords } from './words.js';
import { makeAsk } from './ask.js';
import { makeBest } from './best.js';
import { makeTools } from './tools.js';
import { makeOrders, ORDERS } from './orders.js';
import { makeFollow, CALL } from './follow.js';
import { makeTune } from './tune.js';
import { makeTrouble } from './trouble.js';
import { gasLook } from './light.js';
import { createSound } from './sound/sound.js';
import { Machine } from './machine/index.js';
const $ = s => document.querySelector(s), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), nap = ms => new Promise(r => setTimeout(r, ms)), t0 = performance.now();
// bytes lie in the page seven bits to a letter; three letters a page may not carry are written as others
const bytes = id => { const n = $('#' + id); if (!n) return null; const s = n.textContent, L = s.length, o = new Uint8Array(L * 7 >> 3); n.remove(); let a = 0, k = 0, j = 0; for (let i = 0; i < L; i++) { let c = s.charCodeAt(i); if (c > 127) c = c === 161 ? 0 : c === 162 ? 13 : 60; a = a << 7 | c; k += 7; if (k >= 8) { k -= 8; o[j++] = a >> k & 255; a &= (1 << k) - 1; } } return o.subarray(0, j); };
const inflate = async b => { const d = new DecompressionStream('gzip'), w = d.writable.getWriter(); w.write(b).catch(() => {}); w.close().catch(() => {}); return new Response(d.readable).text(); };
async function start() {
  await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));
  const data = JSON.parse(await inflate(bytes('data'))), C = data.crew, body = document.body.classList, ui = $('#ui'), stage = $('#stage'), canvas = $('#c'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  C.X0 = C.ENDS[0]; C.X1 = C.ENDS[1]; const S = makeEngine(data);
  const V = makeEye(S, C, calm); S.th = 27; S.pose(); S.reshake(); await nap(0);
  Machine.stub?.(C);
  const m = await Machine.open(canvas, bytes('machine'), { onProgress() {} }); const move = makeMotion(m.K); Object.assign(m.state, { fire: m.state.fire || new Float32Array(14), fireRGB: m.state.fireRGB || new Float32Array(42) });
  const words = makeWords($('#say'), V), follow = makeFollow(S, C, V, m, move, words); S.man = makeOrders(S, V, words, data); window.addEventListener('resize', () => m.resize?.(innerWidth, innerHeight, Math.min(devicePixelRatio || 1, 2)));
  const NUM = ['No fire is', 'One fire is', 'Two fires are', 'Three fires are'], COUNT = ['none', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen'], cap = s => s[0].toUpperCase() + s.slice(1), left = () => `${cap(COUNT[S.n - S.cut.size] || String(S.n - S.cut.size))} push the ship.`;
  const give = load => { const o = ORDERS.reduce((a, b) => Math.abs(b.load - load) < Math.abs(a.load - load) ? b : a); tools.set(o); S.man.give(o); }, tune = makeTune(S, words, data);
  const cutOut = c => { const out = !S.cut.has(c); if (out && S.cut.size >= 3) return words.now(`${NUM[3]} out. I will not turn with four.`); if (S.man.on) return words.now('Not now. Give me an order ahead first.'); ask.hide(); S.setCut(c, out, 'rail'); S.sound?.once('lever', { cyl: c + 1 }); used.fire = true; if (!V.ride(c, out, () => words.now(out ? `Nothing. ${left()}` : `There. ${left()}`))) words.now(left()); };
  // what a hand can do with the piece it has touched: climb in, put a fire out, or follow what runs through it
  const isCyl = h => h.unit && !/^(bedplate|turbos)\//.test(h.id) && h.unit <= S.n, acts = (h, r) => { const L = [], c = isCyl(h) ? h.unit - 1 : V.wAt(h.point[0]) + .5 | 0;
    if (/door|relief valve|dog|handle/.test(h.name) && /^frames\//.test(h.id) && !V.inside) L.push({ text: 'Climb in', do() { ask.hide(); used.door = true; V.enter(4, c); } });
    const small = /\b(screw|washer|nut|bolt|stud|gasket|O ring|rivet|split pin)\b/.test(h.name);
    if (isCyl(h) && !small && (/^fuel\/(?!.*(sheet|panel|tray|cable|lid|door|cover))/.test(h.id) || /^(pistons\/piston crown|running\/crosshead pin|covers\/(cylinder cover|starting valve))/.test(h.id))) L.push({ text: S.cut.has(c) ? `Light cylinder ${c + 1} again` : `Put cylinder ${c + 1} out`, do: () => cutOut(c) });
    const id = h.id, w = S.n > c && !small; if (!small && /^valves\/(valve spindle|actuator|air spring (piston|housing|cylinder)|thrust|seat ring|valve seat)/.test(id)) L.push({ text: 'Shut it earlier', do: () => tune.turn('valve', -4, 'Shut 4 degrees earlier:') }, { text: 'Shut it later', do: () => tune.turn('valve', 4, 'Shut 4 degrees later:') });
    if (!small && /^fuel\/(injector|injection|nozzle|control valve|rail valve|fuel quantity|quantity|high-pressure)/.test(id)) L.push({ text: 'Fire earlier', do: () => tune.turn('fire', -2, 'Fuel 2 degrees earlier:') }, { text: 'Fire later', do: () => tune.turn('fire', 2, 'Fuel 2 degrees later:') });
    if (!small && /^air\/(cooler|cooling fin|water box)/.test(id)) L.push(tune.sea ? { text: 'Back to cool water', do() { tune.sea = 0; tune.solve(); words.now('Cool sea again.'); ask.redraw(); } } : { text: 'Sail into warm sea', do() { tune.turn('sea', 11, 'Sea water of 36 degrees:'); ask.redraw(); } });
    if (w && /^jackets\/(oil injection|oil distributor|cylinder oil|cylinder liner, honed)/.test(id)) L.push({ text: trouble.dry.has(c) ? 'Give it oil again' : 'Stop its oil', do() { ask.hide(); trouble.give('oil', c); } });
    if (w && /^(covers|jackets|pipework)\/.*(water (outlet|inlet)|cooling water|vent cock)/.test(id)) L.push({ text: trouble.shut.has(c) ? 'Open its water' : 'Shut its water', do() { ask.hide(); trouble.give('water', c); } });
    if (w && /^pistons\/piston ring \d/.test(id)) L.push({ text: trouble.broken === c ? 'Fit new rings' : 'Break this ring', do() { ask.hide(); trouble.breakRing(c); } });
    if (w && /piston underside drain|scavenge.*drain/.test(id)) L.push({ text: trouble.clog.has(c) ? 'Open this drain' : 'Block this drain', do() { ask.hide(); trouble.block(c); } });
    if (!small && /^running\/(crosshead (pin|bearing|shell)|knee|oil)/.test(id)) L.push({ text: trouble.xoil ? 'Stop its oil' : 'Oil again', do() { ask.hide(); trouble.give('cross', c); } });
    for (const f of r?.flow || []) if (CALL[f]) L.push({ text: CALL[f], do() { ask.hide(); used.follow = true; V.leave(); follow.go(f, c); } }); return L; };
  // the reading of this moment, where a piece has one: from the computed cycle, or from the sums of trouble.js
  const exh = c => Math.round(S.dead(c) ? S.at('T', 150, true) - 273 : S.num('texh_K') - 273 + trouble.exhaust[c]), fig = { exhaust_C: c => `${exh(c)} °C now`, water_C: c => `${Math.round(trouble.water[c])} °C now`, turbo_rpm: () => `${(Math.round(S.num('tc_rpm') * Math.min(1, Math.abs(S.rpmNow) / S.num('rpm')) / 100) * 100).toLocaleString('en-US')} turns a minute`, rail_bar: () => `${Math.round(S.num('rail'))} bar now`, shot_g: c => S.dead(c) ? 'No fuel now' : `${Math.round(S.num('fuel_per_stroke_g'))} grams a shot`, rpm: () => `${Math.abs(S.rpmNow).toFixed(1)} turns a minute`, scav_bar: () => `${S.num('pscav').toFixed(1)} bar now`, power: () => `${Math.round(S.num('power_kW') / 1000)} megawatts`,
    cyl: c => { const d = S.turn(c), dead = S.dead(c); return V.factor < .2 ? `${S.at('p', d, dead).toFixed(S.at('p', d, dead) < 20 ? 1 : 0)} bar, ${Math.round(S.at('T', d, dead) - 273).toLocaleString('en-US')} °C now` : dead ? 'No fire. Only air goes up and down.' : `${Math.round(S.num('pmax'))} bar, ${Math.round(Math.abs(S.rpmNow))} times a minute`; } };
  const AUTO = [[/^exhaust\/(gas temp|thermoc)/, 'exhaust_C'], [/cooling water thermometer/, 'water_C'], [/^pistons\/piston crown|^covers\/cylinder cover$|^covers\/indicator/, 'cyl'], [/^turbos\/(compressor wheel|rotor shaft|turbine blade)/, 'turbo_rpm'], [/^fuel\/fuel rail/, 'rail_bar'], [/^fuel\/(fuel quantity|quantity|nozzle)/, 'shot_g'], [/toothed ring|turning wheel|propeller shaft/, 'rpm']];
  const live = (h, r) => { const k = r?.live || AUTO.find(a => a[0].test(h.id))?.[1], c = h.unit && h.unit <= S.n ? h.unit - 1 : clamp(Math.round(V.wAt(h.point[0])), 0, S.n - 1); return k && fig[k] ? fig[k](c) : ''; };
  const used = { touch: false, door: false, hold: false, turn: false, fire: false, follow: false }, ask = makeAsk(ui, V, m, move, S, data, acts, live), tools = makeTools(ui, S, V, { order: o => { S.man.give(o); if (o.load > 0 && !S.man.on) words.now(`${o.name}. ${Math.round(S.num('rpm'))} turns a minute.`); }, notch: () => S.sound?.once('telegraph'), ask: o => words.now(`${o.name}. ${Math.round(Math.abs(S.rpmNow))} turns a minute${S.man.on || S.load < .05 ? '' : `, ${Math.round(S.num('power_kW') / 1000)} megawatts`}.`), answer: () => S.man.answer.a, tug: k => tools.nudge(k) }), trouble = makeTrouble(S, V, m, words, data, tools, give);
  ask.ontouch = () => { used.touch = true; }; V.onroom = () => { ask.hide(); ui.classList.toggle('in', V.inside); $('#first').classList.add('off'); };
  const best = makeBest(ui, V, m, move, S, ask, data);
  // a finger is wide: where the piece right under it has only its group's words, one with words of its own close by is meant
  const reach = (x, y) => { let h = m.pick(x, y), k = h ? ask.rank(h.id) : 0; if (k > 1) return h; for (const r of [9, 18, 27]) { let b = null, bk = 1; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4 + r, q = m.pick(x + r * Math.cos(a), y + r * Math.sin(a)); if (!q) continue; const w = /^room\//.test(q.id) && !(h && /^room\//.test(h.id)) ? 0 : ask.rank(q.id); if (w > bk) { b = q; bk = w; } } if (b) return b; } return h; };
  makeHands(stage, V, { where: (x, y) => m.pick(x, y)?.point, moved: () => { used.turn = true; idle = 0; }, hold: () => { used.hold = true; idle = 0; }, down: () => { idle = 0; $('#first').classList.add('off'); }, escape: () => ask.open ? ask.hide() : V.leave(), tap: (x, y) => { const h = best.near(x, y) || reach(x, y); if (h) best.done(h.id); if (!h || /^room\//.test(h.id) && !ask.row(h.id)) return ask.hide(); V.near = null; ask.touch(h); } });
  // the ways in, one at a time, each only if you have not found it yourself, and only while nothing else is going on
  let idle = 0; const HINT = [['touch', 'Touch any part of me. It answers.'], ['turn', 'Walk round me. Two fingers bring you closer.'], ['cut', 'Draw the red blade through me.', 'cut'], ['door', 'Climb in through this door.', null, () => V.enter(4, V.bay)], ['hold', 'Hold still. I slow down for you.'], ['open', 'Pull the chain. I come apart.', 'open'], ['tel', 'Give me an order.', 'tel']], told = new Set();
  const hint = () => { for (const [k, t, n, go] of HINT) if (!told.has(k) && !used[k] && !tools.used[k]) { told.add(k); if (V.inside && k !== 'hold' && k !== 'tel') continue; words.now(k === 'door' ? `Climb in to cylinder ${V.bay + 1}.` : t, go); if (n) tools.nudge(n); idle = 0; return; } };
  // sound only by the headphones: somebody may be sitting in a train
  const ears = $('#ears'); let audio = null, runs = false, off = false; const feed = () => { if (!audio || !runs) return; const k = S.load + '/' + S.cut.size; if (k !== feed.key) { feed.key = k; feed.row = S.rowNow(); } const all = S.X.map((_, i) => i + 1); audio.update({ t: S.t, theta: S.th, omega: S.rpmNow * Math.PI / 30 * S.slow, slow: 1 / S.slow, height: V.now.eye[2] / 1000, bay: V.w + 1, cycle: feed.row, firingOrder: S.order, cut: all.filter(c => S.dead(c - 1)), air: S.man.on ? all.filter(c => S.man.air[c - 1] > .5) : null, faults: trouble.sound }); };
  ears.addEventListener('click', async () => { if (!runs) { audio ||= S.sound = createSound(data.engine); try { await audio.start(); } catch (x) { console.warn(x); return; } runs = true; } else { off = !off; audio.mute(off); } ears.classList.add('used'); ears.setAttribute('aria-pressed', String(!off)); ears.setAttribute('aria-label', off ? 'Sound: off' : 'Sound: on'); });
  const sEl = $('#stagesay'), stages = data.stages || []; let step = -1; const stageSay = () => { const e = m.state.explode || 0, k = e < .004 || !stages.length ? -1 : clamp(m.stage ?? Math.floor(e * stages.length), 0, stages.length - 1); if (k !== step) { step = k; if (k >= 0) sEl.textContent = stages[k].say; sEl.classList.toggle('on', k >= 0); } };
  const clock = $('#clock'), look = [0, 0, 0, 0]; let ghost = 0, blade = 0, slowSaid = 0;
  const paint = dt => {
    const pose = V.update(dt), s = m.state; m.camera = pose; s.th = S.th; for (let i = 0; i < S.n; i++) { const d = S.turn(i), dead = S.dead(i), [r, g, b] = gasLook(S.at('hrr', d, dead) * S.num('rpm') * 6e-6, S.at('xb', d, dead), S.at('T', d, dead), S.at('Tb', d, dead), d, look); s.fire[i] = Math.max(r, g, b); s.fireRGB[i * 3] = r; s.fireRGB[i * 3 + 1] = g; s.fireRGB[i * 3 + 2] = b; }
    s.explode += (tools.open - (s.explode || 0)) * Math.min(1, dt * 7); blade += (tools.cut - blade) * Math.min(1, dt * 14); if (blade < .004 && !tools.cut) blade = 0;
    // the blade: across me when you stand at the side, through me like a loaf when you stand at an end; a room brings its own
    if (V.cutY !== null) s.cut = { p: [0, V.cutY, 0], n: [0, V.side, 0], whole: true }; else if (blade > 0) { const o = V.out(), side = Math.abs(Math.cos(o.yaw)) > .42, f = blade; if (o.pitch > .85) s.cut = { p: [0, 0, 11800 - f * 12500], n: [0, 0, 1], whole: false }; else if (side) { const n = Math.cos(o.yaw) > 0 ? -1 : 1; s.cut = { p: [0, n * (2900 - f * 4300), 0], n: [0, n, 0], whole: f < .86 }; } else { const n = Math.sin(o.yaw) > 0 ? 1 : -1, a = n < 0 ? C.X0 : C.X1, b = n < 0 ? C.X1 : C.X0; s.cut = { p: [a + (b - a) * f, 0, 0], n: [n, 0, 0], whole: false }; } } else s.cut = null;
    const want = follow.ghost ? .5 : ask.open ? .55 : 0; ghost += (want - ghost) * Math.min(1, dt * 5); s.ghost = ghost; s.dark = V.k > .3 && V.c > 3.3 ? clamp((V.c - 3.3) / .6, 0, 1) * clamp((V.k - .3) * 2, 0, 1) : 0; s.lamp = Math.max(s.dark, V.k * .5); s.eyes = S.man.eyes;
    m.draw(dt); };
  let last = performance.now(), lit = false, bad = 0; const frame = now => { const dt = Math.min(.1, Math.max(.001, (now - last) / 1000)); last = now; try { S.step(dt, V.slow(dt)); paint(dt); ask.update(dt); best.update(dt, V.dragging || V.hold || V.script || words.busy || ask.open || !!tools.open || !told.size && !used.turn && S.t < 5);  trouble.update(dt, words.busy); words.update(dt); stageSay(); tools.update(dt, V.touched && !V.script); feed(); } catch (e) { if (!(bad++ % 300)) console.error(e); }   // one bad picture must not stop the engine
    idle += V.dragging || V.script || words.busy || ask.open ? 0 : dt; if (idle > (told.size ? 11 : 6)) { V.touched = true; hint(); }
    const q = 1 / V.factor, c = S.man.on && S.man.clock ? S.man.clock : trouble.clock && !V.hold ? trouble.clock : V.hold && q > 1.5 ? `Slowed ${q > 900 ? '1,000' : q > 95 ? Math.round(q / 100) * 100 : q > 14 ? Math.round(q / 10) * 10 : Math.max(2, Math.round(q))} times` : ''; if (c) { clock.textContent = c; $('#first').classList.add('off'); } clock.classList.toggle('on', !!c);
    if (!lit) { lit = true; body.add('live'); console.info(`first live picture ${Math.round(performance.now() - t0)} ms`); } requestAnimationFrame(frame); };
  window.__engine = { S, V, m, tune, trouble, ask, tools, follow, words, paint, cutOut, used, data, stats: () => ({ ...m.stats, load: S.load, rpm: +S.rpmNow.toFixed(1), th: +(S.th % 360).toFixed(1), time: V.factor }) };
  requestAnimationFrame(frame);
}
start().catch(e => { console.error(e); document.body.classList.add('flat'); });
