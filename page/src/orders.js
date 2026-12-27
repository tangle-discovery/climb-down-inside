// The telegraph and what follows from it. The order comes from your hand, physics/manoeuvre.js says what shaft and ship do about it:
// the fires go out one after another, the sea goes on turning the engine, air pushes the pistons without fire, the shaft comes round the other way.
import { makeManoeuvre } from './physics/manoeuvre.js';
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mod = d => (d % 360 + 360) % 360;
// A real telegraph has STOP on top, ahead on one side and astern on the other. Full ahead is the maker's manoeuvring load (OPS11 p59), the steps below it are assumed, in even steps of speed; astern goes no further than that load.
// Nobody goes to sea on the full rating: owners sail at 85 to 90 % of it, so the sea speed here is 85 % (assumed).
export const ORDERS = [
  { name: 'Full astern', face: 'FULL', load: -.35 }, { name: 'Half astern', face: 'HALF', load: -.25 }, { name: 'Slow astern', face: 'SLOW', load: -.15 }, { name: 'Stop', face: 'STOP', load: 0 },
  { name: 'Dead slow ahead', face: 'DEAD SLOW', load: .10 }, { name: 'Slow ahead', face: 'SLOW', load: .15 }, { name: 'Half ahead', face: 'HALF', load: .25 }, { name: 'Full ahead', face: 'FULL', load: .35 }, { name: 'Sea speed', face: 'SEA SPEED', load: .85 }, { name: 'Full rating', face: 'FULL RATING', load: 1 }, { name: 'Past full', face: 'PAST FULL', load: 1.10, past: true },
];
{ let up = .25, down = -.25; for (const o of ORDERS) if (!o.load) { o.a = 0; o.w = .25; } else if (o.load > 0) { o.w = .182; o.a = up + o.w; up += 2 * o.w; } for (const o of [...ORDERS].reverse()) if (o.load < 0) { o.w = .23; o.a = down - o.w; down -= 2 * o.w; } }   // radians from upright
export const START = ORDERS.findIndex(o => o.name === 'Full rating'), LOW = ORDERS[0].a - ORDERS[0].w, HIGH = ORDERS.at(-1).a + ORDERS.at(-1).w;
export function makeOrders(S, V, say, data) {
  const n = S.n, p = k => S.v('manoeuvre.' + k), phys = makeManoeuvre(data.engine, data.cycles), lit = S.lit, said = new Set();
  const M = { on: false, still: false, hurry: 1, eyes: 0, get st() { return st; }, air: new Float32Array(n), order: ORDERS[START], answer: ORDERS[START], stood: 0, clock: '' };
  let st = phys.state, want = 1, sent = 1, since = 0, bell = -1, turned = 0;
  // from sea to sea the governor does it as before; STOP and ASTERN, and any order while she is not running ahead, go through the manoeuvre
  M.give = o => { const same = M.order === o; if (same) return; M.order = o; sent = o.load; bell = .9; since = 0; turned = 0; S.sound?.once('telegraph');
    if (!M.on && o.load > 0) { S.setLoad(o.load); S.reshake(); return; } if (!M.on) { M.on = true; st = phys.reset(S.load); S.modes = null; } said.clear(); phys.order(o.load); };
  const to = S.v('starting.valve_close') ?? 100, off = () => { M.on = M.still = false; M.hurry = 1; M.air.fill(0); lit.fill(1); S.dir = 1; S.setLoad(M.order.load); S.reshake(); };
  const line = (id, ...w) => { if (said.has(id)) return; said.add(id); say.now(...w); };
  const run = S.step; S.step = (dt, slow) => {
    since += dt; if (bell > 0 && (bell -= dt) <= 0) { M.answer = M.order; S.sound?.once('answer'); }
    { let near = 9; for (let i = 0; i < n; i++) if (!S.dead(i)) near = Math.min(near, Math.abs(i - V.w)); const k = M.on ? clamp((near - 1) / 2, 0, 1) : 0; M.eyes += (k - M.eyes) * Math.min(1, dt * (k > M.eyes ? .9 : 4)); }   // eyes open up when the fires are gone
    if (!M.on) return run(dt, slow);
    // the ship needs half an hour for what you want to see in a minute, so between the turns that matter her clock runs faster, and the line says how late it is
    const f = 1 - Math.exp(-dt * .7), rate = dt * slow; M.hurry = Math.exp(Math.log(M.hurry) + (Math.log(want) - Math.log(M.hurry)) * (want < M.hurry ? Math.min(1, dt * 6) : f)); if (slow < .5) M.hurry = 1;
    phys.step(rate * M.hurry); const w = st.rpm, a0 = S.th; S.rpmNow = w; S.rpm = Math.abs(w); S.slow = slow; S.t += rate; S.heave[0] *= 1 - f; S.heave[1] *= 1 - f; const move = w * 6 * rate; S.th = ((S.th + move) % 360000 + 360000) % 360000; turned += Math.abs(move); if (Math.abs(w) > .05) S.dir = w < 0 ? -1 : 1;
    for (let i = 0; i < n; i++) { const was = mod(a0 - S.lag[i]), q = S.dir < 0 ? mod(-was) : was; if (q + Math.abs(move) >= 360) lit[i] = st.firing && !S.cut.has(i) ? 1 : 0; }   // a cylinder lights, or stays dark, when its own piston comes over the top
    S.pose(); const o = Math.sign(sent) || 1, blow = !!st.air_flow; for (let i = 0; i < n; i++) { const c = o < 0 ? mod(-S.deg[i]) : S.deg[i], c1 = c > 180 ? c - 360 : c; M.air[i] += ((blow && c1 >= (st.braking ? -90 : 0) && c1 <= to ? 1 : 0) - M.air[i]) * Math.min(1, rate * 14); }
    if (st.firing) { const L = clamp(st.load, S.minLoad, S.maxLoad); if (Math.abs(L - S.load) > .02) S.setLoad(L); } else if (S.load > S.minLoad && turned > 360) S.setLoad(Math.max(S.minLoad, S.load - Math.max(.02, dt * .3)));
    M.still = st.phase === 'stand' || st.phase === 'nostart'; M.stood = M.still ? M.stood + rate * M.hurry : 0; tell();
    if (sent > 0 && st.phase === 'run' && lit.every((q, i) => q || S.cut.has(i)) && (Math.abs(st.rpm - row(sent)) < .03 * Math.abs(st.rpm_ordered) || since > 45)) off(); };
  const row = load => { const L = S.load; S.setLoad(load); const r = S.num('rpm'); S.setLoad(L); return r; };
  M.slow = w => { if (!M.on || V.hold) return w; if (!sent && turned < 420) return 1 / 9; return M.still ? 1 : st.phase === 'run' && !lit.every((q, i) => q || S.cut.has(i)) ? 1 / 3 : 1; };   // first turn after STOP: slow enough to count the fires going out
  const turnTo = S.turnTo; S.turnTo = d => { if (!M.on || Math.abs(st.rpm) > 12) turnTo(d); }; const doors = p('doors_shut_min') ?? 20;
  function tell() { const ph = st.phase, a = Math.sign(sent), slowDown = (S.v('starting.brake_speed') || .36) * S.v('rating.speed') * 1.12; want = 1;
    if (!sent && ph === 'coast') want = turned > 800 ? 60 : 1; else if (ph === 'stand' && !sent) want = since > 4 && M.stood < doors * 60 + 20 ? 75 : 1; else if (ph === 'coast') want = Math.abs(st.rpm) > slowDown ? 30 : 1; else if (ph === 'run' && turned > 1500 && Math.abs(st.rpm - st.rpm_ordered) > 1.5) want = 40; else if (ph === 'run' && sent < 0 && turned > 1500 && st.ship_kn > -4) want = 40;
    if (!sent && ph === 'coast') { line('fuel', 'Stop. No more fuel for me.'); if (turned > 520) line('dark', 'My fires are out. And still I turn.'); if (turned > 3600) line('way', 'The ship drags her propeller through the sea. It turns me.'); }
    if (ph === 'stand' && !sent) { line('stand', 'Now I stand.'); if (M.stood > 300) line('doors', `My doors stay shut for ${doors} minutes. Something in here may still be hot.`); if (M.stood >= doors * 60) line('open', `${doors} minutes. Now you could climb in to me.`); }
    if (sent < 0 && ph === 'coast' && st.rpm > slowDown) line('fast', 'Astern? For some minutes only the fuel is off. The sea must let go of me first.');
    if (a && ph === 'air' || ph === 'brake') line('air', 'Air. It pushes my pistons down without a fire.'); if (sent < 0 && ph === 'run' && st.rpm < 0 && turned > 700) line('astern', 'Now I turn the other way.');
    if (ph === 'nostart') { if (!said.has('empty')) S.sound?.once('noair', { cyl: V.bay + 1 }); line('empty', st.why === 'no_air' ? 'No air, no start.' : 'I cannot turn round yet. The ship is too fast.'); }
    const w = Math.round(Math.abs(st.rpm)), kn = Math.round(Math.abs(st.ship_kn)), m = Math.floor(st.time_s / 60), back = st.ship_kn < -.5 ? ' astern' : ''; M.clock = m || M.hurry > 2.5 ? `${m ? `${m} minute${m > 1 ? 's' : ''} later. ` : ''}${kn ? `The ship ${sent ? '' : 'still '}makes ${kn} knots${back}` : 'The ship lies still'}. ${w ? `I make ${w} turns a minute${st.rpm < 0 ? ' astern' : ''}.` : 'I stand.'}` : ''; }
  return M;
}
