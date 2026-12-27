// Stop, astern, starting air. The telegraph gives the order, physics/manoeuvre.js says what shaft and ship do about it, and here it becomes something you see:
// the fires go out one after another, the sea goes on turning the engine, air pushes the pistons without fire, the shaft comes round the other way.
import { makeManoeuvre } from './physics/manoeuvre.js';
import { Mesh } from './props.js';
import { MAT } from './mats.js';
import { ORDERS, START } from './ui.js';
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mod = d => (d % 360 + 360) % 360;
export function makeOrders(S, R, V, ui, data) {
  const n = S.n, p = k => S.v('manoeuvre.' + k), phys = makeManoeuvre(data.engine, data.cycles), T = R.THREE, lit = S.lit, said = new Set();
  const M = { on: false, still: false, hurry: 1, get st() { return st; }, air: new Float32Array(n), twist: 1, order: ORDERS[START], answer: ORDERS[START], stood: 0, clock: '', lamp: 0, dir: 1 };
  let st = phys.state, want = 1, sent = 1, since = 0, bell = -1, turned = 0, base = null, eye = 0, lastPhase = 'run', over = 0;
  // an order: from sea to sea the governor does it as before; STOP and ASTERN, and any order while she is not running ahead, go through the manoeuvre
  M.give = o => { const same = M.order === o; M.order = o; sent = o.load; bell = .9; since = 0; turned = 0; over = 0; if (same) return true; if (!M.on && o.load > 0) return false;
    if (!M.on) { M.on = true; st = phys.reset(S.load); base = S.modes; S.modes = null; }
    said.clear(); phys.order(o.load); return true; };
  // which cylinder has air: its starting valve opens in the direction ordered, a little after top, and shuts when the exhaust ports are near
  const from = 0, to = S.v('starting.valve_close') ?? 100, off = () => { M.on = M.still = false; M.hurry = 1; M.air.fill(0); lit.fill(1); S.dir = 1; S.setLoad(M.order.load); S.reshake(); };
  const line = (id, ...w) => { if (said.has(id)) return; said.add(id); ui.now(...w); };
  const run = S.step; S.step = (dt, slow) => {
    since += dt; if (bell > 0 && (bell -= dt) <= 0) { M.answer = M.order; S.sound?.once('answer'); }
    // eyes open up when the fires are gone: the same lamps, seen by somebody who has got used to the dark
    { let near = 9; for (let i = 0; i < n; i++) if (!S.dead(i)) near = Math.min(near, Math.abs(i - V.w)); const k = M.on && V.w > -.5 ? clamp((near - 1) / 2, 0, 1) : 0; eye += (k - eye) * Math.min(1, dt * (k > eye ? .9 : 4)); R.U.uExposure.value = 1 + 3 * eye; }
    if (!M.on) return run(dt, slow);
    // the ship needs half an hour for what you want to see in a minute, so between the turns that matter her clock runs faster, and the line below says how late it is
    const f = 1 - Math.exp(-dt * .7), rate = dt * slow; M.hurry = Math.exp(Math.log(M.hurry) + (Math.log(want) - Math.log(M.hurry)) * (want < M.hurry ? Math.min(1, dt * 6) : f)); if (slow < .5) M.hurry = 1;
    phys.step(rate * M.hurry); const w = st.rpm, a0 = S.th; S.rpmNow = w; S.rpm = Math.abs(w); S.slow = slow; S.t += rate; S.heave[0] *= 1 - f; S.heave[1] *= 1 - f; const move = w * 6 * rate; S.th = ((S.th + move) % 360000 + 360000) % 360000; turned += Math.abs(move); if (Math.abs(w) > .05) S.dir = w < 0 ? -1 : 1;
    // a cylinder lights, or stays dark, when its own piston comes over the top
    for (let i = 0; i < n; i++) { const was = mod(a0 - S.lag[i]), q = S.dir < 0 ? mod(-was) : was; if (q + Math.abs(move) >= 360) lit[i] = st.firing && !S.cut.has(i) ? 1 : 0; }
    S.pose(); const o = Math.sign(sent) || 1, blow = !!st.air_flow; for (let i = 0; i < n; i++) { const c = o < 0 ? mod(-S.deg[i]) : S.deg[i], c1 = c > 180 ? c - 360 : c; M.air[i] += ((blow && c1 >= (st.braking ? -90 : from) && c1 <= to ? 1 : 0) - M.air[i]) * Math.min(1, rate * 14); }
    if (st.firing) { const L = clamp(st.load, S.minLoad, S.maxLoad); if (Math.abs(L - S.load) > .02) S.setLoad(L); } else if (S.load > S.minLoad && turned > 360) S.setLoad(Math.max(S.minLoad, S.load - Math.max(.02, dt * .3)));
    M.still = st.phase === 'stand' || st.phase === 'nostart'; M.stood = M.still ? M.stood + rate * M.hurry : 0; tell(dt); lastPhase = st.phase;
    if (sent > 0 && st.phase === 'run' && lit.every((q, i) => q || S.cut.has(i)) && (Math.abs(st.rpm - row(sent)) < .03 * Math.abs(st.rpm_ordered) || since > 45)) off(); };
  const row = load => { const L = S.load; S.setLoad(load); const r = S.num('rpm'); S.setLoad(L); return r; };
  // how fast the picture runs. First turn after STOP: slow enough to count the fires going out
  M.slow = w => { if (!M.on) return w; V.coming = 0; if (V.hold || V.latch) return w; if (!sent && turned < 420) return 1 / 9; return M.still ? 1 : st.phase === 'run' && !lit.every((q, i) => q || S.cut.has(i)) ? 1 / 3 : 1; };
  const turnTo = S.turnTo; S.turnTo = d => { if (!M.on || Math.abs(st.rpm) > 12) turnTo(d); };   // you cannot step off the ladder a moment later beside an engine that stands
  const doors = p('doors_shut_min') ?? 20;
  function tell(dt) { const ph = st.phase, a = Math.sign(sent); 
    const slowDown = (S.v('starting.brake_speed') || .36) * S.v('rating.speed') * 1.12; want = 1;
    if (!sent && ph === 'coast') want = turned > 800 ? 60 : 1; else if (ph === 'stand' && !sent) want = since > 4 && M.stood < doors * 60 + 20 ? 75 : 1; else if (ph === 'coast') want = Math.abs(st.rpm) > slowDown ? 30 : 1; else if (ph === 'run' && turned > 1500 && Math.abs(st.rpm - st.rpm_ordered) > 1.5) want = 40; else if (ph === 'run' && sent < 0 && turned > 1500 && st.ship_kn > -4) want = 40;
    const w = Math.round(Math.abs(st.rpm)), kn = Math.round(Math.abs(st.ship_kn)), sea = { claim: `No fuel goes in. The ship still makes ${kn} knots, the water turns her propeller, and the propeller turns the engine until the water is too slow for it.`, model: { verdict: 'computed', file: 'page/src/physics/manoeuvre.js' } };
    if (!sent && ph === 'coast') { line('fuel', 'Stop. No more fuel for me.', null, 2.6); if (turned > 520) line('dark', 'My fires are out. And still I turn.', null, 3.4); if (turned > 3600) line('way', 'The ship drags her propeller through the sea. It turns me.', sea, 5); }
    if (ph === 'stand' && !sent) { line('stand', 'Now I stand.', null, 3); if (M.stood > 300) line('doors', `My doors stay shut for ${doors} minutes. Something in here may still be hot.`, { claim: `After a stop because a part ran hot, no crankcase door may be opened for at least ${doors} minutes. Fresh air could light the oil mist.`, source: { title: 'Operating manual RT-flex96C', page: 'printed p. 81' } }, 6); if (M.stood >= doors * 60) line('open', `${doors} minutes. Now you could climb in to me.`, null, 5); }
    if (sent < 0 && ph === 'coast' && st.rpm > slowDown) line('fast', 'Astern? For some minutes only the fuel is off. The sea must let go of me first.', { ...sea, claim: `Starting air can only hold the shaft below about ${Math.round(slowDown / 1.12)} turns a minute. Until the ship is slow enough, her propeller keeps the engine turning ahead.` }, 5);
    if (a && ph === 'air' || ph === 'brake') line('air', 'Air. It pushes my pistons down without a fire.', null, 3.6); if (sent < 0 && ph === 'run' && st.rpm < 0 && turned > 700) line('astern', 'Now I turn the other way.', null, 4);
    if (ph === 'nostart') { if (!said.has('empty')) S.sound?.once('noair', { cyl: V.bay + 1 }); line('empty', st.why === 'no_air' ? 'No air, no start.' : 'I cannot turn round yet. The ship is too fast.', { claim: `Every start costs air. Below ${S.v('starting.air_alarm')} bar no start is given; the compressors need about an hour to fill the bottles.`, model: { verdict: 'computed', file: 'page/src/physics/manoeuvre.js' } }, 5); }
    const m = Math.floor(st.time_s / 60), back = st.ship_kn < -.5 ? ' astern' : ''; M.clock = V.factor < .3 && !m ? '' : m || M.hurry > 2.5 ? `${m ? `${m} minute${m > 1 ? 's' : ''} later. ` : ''}${kn ? `The ship ${sent ? '' : 'still '}makes ${kn} knots${back}` : 'The ship lies still'}. ${w ? `I make ${w} turns a minute${st.rpm < 0 ? ' astern' : ''}.` : 'I stand.'}` : ''; }
  // gauge of the starting air, on top of the counter: a brass case, a face from the sign sheet, one hand
  const g = new Mesh(), s = new Mesh(), h = new Mesh(), r = R.signs.rects.air, seg = 32, uM = { value: new T.Matrix4() }, uA = { value: 0 };
  g.spin([[.030, -.03], [.040, -.028], [.043, -.022], [.043, .002], [.041, .005], [.038, .004], [.037, .0005]], MAT.brass, seg); g.tube([[0, -.04, -.015], [0, -.075, -.015]], .008, MAT.brass, 8);
  { const cu = (r[0] + r[2]) / 2, cv = (r[1] + r[3]) / 2, k = (r[2] - r[0]) / 2 * .98, c = s.v([0, 0, .001], [0, 0, 1], MAT.sign, [cu, cv, 0]), q = []; for (let i = 0; i < seg; i++) { const a = i / seg * 6.2832; q.push(s.v([Math.cos(a) * .0374, Math.sin(a) * .0374, .001], [0, 0, 1], MAT.sign, [cu + Math.cos(a) * k, cv - Math.sin(a) * k, 0])); } for (let i = 0; i < seg; i++) s.i.push(c, q[i], q[(i + 1) % seg]); }
  h.tube([[0, -.009, .004], [0, .024, .004], [0, .031, .004]], [.0022, .0015, .0005], MAT.rubber, 6); h.spin([[.004, .002], [.004, .006], [0, .007]], MAT.brass, 12);
  const add = (k, m, kind, u) => Object.assign(R.addGroup(k, R.raw(m), kind, [[0, 0]]).material.uniforms, u); add('stand_air', g, 6, { uStand: uM }); add('stand_air_sign', s, 6, { uStand: uM }); add('stand_air_hand', h, 7, { uStand: uM, uHand: uA });
  // the answering hand of the telegraph: thin and dark, it follows when the order has been answered
  const b = new Mesh(); b.tube([[0, .010, .006], [0, .066, .006], [0, .080, .006]], [.0040, .0032, .0008], MAT.rubber, 6); const uB = { value: ORDERS[START].a }; add('stand_tel_answer', b, 7, { uHand: uB });
  let up = 0; M.put = (dt, put, cx, cy, cw, tall, px) => { up += ((M.on ? 1 : 0) - up) * Math.min(1, dt * 3); const w = tall ? 64 : 104; put(uM.value, cx, cy - cw * .27 - w * .62 * up + (1 - up) * 120, w * px / .086, .10); uA.value = AIR0 + clamp(st.air_bar / 30, 0, 1.1) * 2 * -AIR0; for (const k of ['stand_air', 'stand_air_sign', 'stand_air_hand']) R.groups[k].mesh.visible = R.groups.stand_cnt.mesh.visible && up > .02; uB.value += (M.answer.a - uB.value) * Math.min(1, dt * 9); };
  // a touch on the telegraph while this goes on: what the shaft and the ship are doing, in numbers
  M.note = () => ui.now(M.clock || `I: ${Math.round(Math.abs(st.rpm))} turns a minute.`, null, 3); return M;
}
export const AIR0 = -2.36;   // the hand at nothing, radians from upright; at 30 bar as far to the other side
