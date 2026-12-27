// What goes wrong, where, and when. The conditions and the words are rows of analysis/failures.json and frontier.jsonl;
// here the engine keeps the readings those rows ask about. Everything follows the hours counter, so turning it back undoes it.
// First the sign, seen or heard. Words only to somebody who stands there.
export function makeFaults(S, V, ui, data) {
  const n = S.n, p = k => S.v('faults.' + k), rows = Object.fromEntries((data.failures || []).map(r => [r.id, r])), told = new Set(), start = S.hours;
  const F = { exhaustC: new Float32Array(n), blister: new Float32Array(n), underC: 0, cold: Math.min(n, S.v('marks.cold_drain_cylinder') || 1) - 1, ring: -1, beat: -1, fire: -1, now: null, sound: {} };
  const cutAt = new Map(), lit = new Map(), out = new Map(), pct = c => Math.min(1, Math.max(0, c)), base = () => S.num('texh_K') - 273.15, cold = () => S.at('T', 150, true) - 273.15;
  for (let i = 0; i < n; i++) F.exhaustC[i] = base();
  S.pulled = new Set();                                                 // plugs pulled by hand at the rail, not only cut by telephone
  F.cut = (i, on, how) => { if (on) { cutAt.set(i, S.hours); if (how === 'rail') S.pulled.add(i); } else { cutAt.delete(i); S.pulled.delete(i); lit.delete(i); } };
  const words = r => ({ claim: `${r.first_sign}. ${r.fails}.`, who: `${r.crew.join('. ')}.`, source: { title: 'Operating manual RT-flex96C', page: r.crew_src } });
  const test = { '>': (a, b) => a > b, '<': (a, b) => a < b }, read = (k, i) => k.startsWith('cycle.') ? k === 'cycle.blowby' ? (i === F.ring || i === F.fire ? p('ring_blowby') : .004) : S.num(k.slice(6)) : { load: S.load, rpm: S.rpm, underPiston_C: i === F.fire ? p('fire_under_piston') : p('under_piston_normal') }[k];
  // a row holds when all its conditions hold; what the page cannot read is never true
  F.holds = (r, i) => (r.when || []).every(w => { const x = read(w.var, i); return x !== undefined && test[w.op](x, w.value); });
  // hours until a cylinder cut by telephone does the next thing; nothing if there is none
  F.soon = () => { let q = 0; if (S.hours >= p('still_firing_from_hours')) for (const [i, at] of cutAt) if (!S.pulled.has(i)) for (const k of ['still_firing_after', 'scavenge_fire_after']) { const d = at + p(k) - S.hours; if (d > .001 && (!q || d < q)) q = d; } return q; };
  let since = 0, room = 0, called = false;
  F.update = (dt, busy) => {
    const h = S.hours, ringC = Math.min(n, p('ring_cylinder')) - 1; F.ring = h >= p('ring_breaks_at') && !S.cut.has(ringC) ? ringC : -1; F.beat = -1;
    // cut by telephone, plugs still in: a worn unit goes on leaking into it. It happened once, on one ship; that only worn units do it is our rule
    for (const [i, at] of cutAt) if (h >= p('still_firing_from_hours') && !S.pulled.has(i) && S.cut.has(i) && h >= at + p('still_firing_after')) { F.beat = i; if (h >= at + p('scavenge_fire_after') && !lit.has(i) && !out.has(i)) lit.set(i, at + p('scavenge_fire_after')); } else if (h < at + p('scavenge_fire_after')) lit.delete(i);
    // the cold drain pipe: thirteen warm, one blocked, and there the sludge waits
    { const i = F.cold, at = start + p('blocked_drain_fire_after'); if (h >= at && !lit.has(i) && !out.has(i) && S.load > .3) lit.set(i, h); else if (h < at) { lit.delete(i); out.delete(i); F.blister[i] = 0; } }
    // a fire under a piston feeds on that piston's fuel. Cut it, pull the plugs, and it burns out
    F.fire = -1; for (const [i, at] of lit) { const starved = S.cut.has(i) && (F.beat !== i); if (starved) { const q = out.get(i) || { h, t: 0 }; q.t += dt; out.set(i, q); if (h - q.h > p('fire_burns_out') || q.t > 45) { lit.delete(i); continue; } } if (F.fire < 0) F.fire = i; F.blister[i] = Math.min(1, F.blister[i] + dt / 14); }
    const m = base(), c = cold(); for (let i = 0; i < n; i++) { const cut = S.cut.has(i); let want = cut ? c : m; if (i === F.ring) want += p('ring_exhaust_rise'); if (i === F.beat) want = c + (m - c) * .8 * pct(.35 + (h - cutAt.get(i) - p('still_firing_after')) / 1.2); if (i === F.fire) want += p('fire_exhaust_rise'); F.exhaustC[i] += (want - F.exhaustC[i]) * Math.min(1, dt / 5); }
    F.underC = F.fire >= 0 ? p('fire_under_piston') : p('under_piston_normal');
    // for the sound, cylinders count from one
    F.sound.ringBlowby = F.ring + 1; F.sound.scavengeFire = F.fire + 1; F.sound.cutStillFiring = F.beat + 1;
    // which of them is worth a word now
    const pick = F.fire >= 0 ? ['scavenge-fire', F.fire] : F.beat >= 0 ? ['beat', F.beat] : F.ring >= 0 ? ['broken-ring', F.ring] : null, key = pick && pick.join(); if (key !== F.now) { F.now = key; since = 0; room = 0; called = false; } since += dt; if (!pick || busy) return;
    const [id, cyl] = pick, row = id === 'beat' ? (data.frontier || []).find(r => r.id === 'cut-cylinder-kept-firing') : rows[id]; if (!row || told.has(key) || id !== 'beat' && !F.holds(row, cyl)) return;
    const near = Math.abs(V.w - cyl) < .6 && !V.dragging, at = near && (id === 'beat' ? V.c > .7 && V.c < 2.4 : id === 'broken-ring' ? V.c > .7 && V.c < 3.3 : V.c > 1.7 && V.c < 4.3); room = at ? room + dt : 0;
    if (since > 5 && room > 3.5) { told.add(key); if (id === 'beat') ui.speak('This happened once, on one ship. They cut one out, and half an hour later its pipe still beat.', { ...row, claim: `${row.claim} ${row.how} It needed a worn unit, just changed over from heavy oil to thin gas oil. That it would happen again here is our guess.` }, 7); else ui.speak(row.line, words(row), 5); }
    // nobody there: I call once
    else if (!called && !at && since > 16 && V.c > .5) { called = true; ui.speak(id === 'beat' ? `Climb to the top. Look at the exhaust of cylinder ${cyl + 1}.` : id === 'broken-ring' ? `Cylinder ${cyl + 1} runs hotter than the rest.` : `Something burns under the piston of cylinder ${cyl + 1}.`, id === 'beat' ? row : words(row), 4); } };
  return F;
}
