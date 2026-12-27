// What I say, and when. A line belongs to a storey and to something you did; one at a time, each once, with quiet between them.
// The words come from frontier.jsonl and analysis/failures.json. Here stands only the moment: ids and the state of the engine that calls them.
const STOREY = ['outside', 'top', 'fire', 'ports', 'crosshead', 'crank'];
const between = (x, a, b) => x > a && x < b;
// c: {at storey 1..5 when settled, else 0; deg of the bay in front, -180..180; slow 1/n; load; hours moved; cut set; since: seconds of page time since}
export const MOMENTS = {
  'oil-at-the-right-moment': c => c.at === 4 && c.slow < 1 / 8 && between(c.deg, -60, -40),
  'why-they-let-the-pressure-go': c => c.at === 4 && c.load <= .26 && c.since.order > 2,
  'bearings-fail-at-the-side': c => c.at === 5 && c.slow < 1 / 20 && c.since.settled > 9,
  'enclosed-crankcase-blinded-the-watch': c => c.at === 5 && c.since.settled > 26,
  'frozen-back-into-line': c => c.at === 5 && c.touched === 'crank_throw',
  'nobody-has-caught-the-acid': c => c.at === 2 && c.load <= .26 && c.since.order > 3,
  'slow-steaming-reversed': c => c.at === 2 && c.load <= .16 && c.since.order > 16,
  'warm-the-wall-found-three-times': c => c.at === 3 && c.load <= .26 && c.since.order > 8,
  'new-liner-wants-dirty-fuel': c => between(c.at, 1, 4) && c.hours < 40 && c.since.hours < 6 && c.since.hours > .6,
  'clover-leaf-stops-itself': c => c.at === 2 && c.hours > 28000 && c.since.hours < 8 && c.since.hours > .8,
  'sparks-in-the-scavenge-belt': c => c.at === 3 && c.load > .7 && c.slow < 1 / 20 && between(c.deg, 140, 152),
  'one-cylinder-of-fourteen': c => c.at === 3 && c.walked > 3,
  'cold-drain-pipe': c => c.at === 3 && c.touched === 'cylinder_jacket',
  'common-rail-ran-away': c => c.at === 2 && c.since.cut > 7 && c.since.cut < 30 && c.cutBy === 'rail',
  'seven-seconds-of-whine': () => false,                                // no caption, on purpose: only the pitch
};
export function makeTalk(S, V, ui, data) {
  const rows = Object.fromEntries((data.frontier || []).map(r => [r.id, r])), said = new Set(), t = { order: 1e3, hours: 1e3, cut: 1e3, settled: 0, spoke: 9 }; let last = 0, walked = 0, bay = V.bay, touched = null, cutBy = null, tc = 0, pending = 0, climb = 0, seen = false, aft = false, asked = false;
  const text = r => (typeof r.voice === 'string' ? r.voice : r.voice?.[0] || r.short);
  S.onorder = () => { t.order = 0; }; const hours = S.onhours; S.onhours = h => { hours?.(h); t.hours = 0; };
  const K = { rows, touch(part) { touched = part; }, cutBy(how) { cutBy = how; },
    // before a cut the note of the turbochargers is kept, so what is said afterwards is what the table gives
    beforeCut() { tc = S.num('tc_rpm'); }, afterCut(out, rode) { t.cut = 0; pending = out ? 1 : 0; climb = out && !rode ? 1 : 0; seen = !!rode; if (out) aft = asked = false; },
    update(dt, busy) {
      for (const k in t) t[k] += dt; const c = V.w < -.2 ? 0 : Math.round(V.c), at = Math.abs(V.c - c) < .02 && !V.dragging ? c : 0; if (at !== last) { last = at; t.settled = 0; touched = null; walked = 0; } if (V.bay !== bay) { bay = V.bay; walked++; }
      if (busy) { t.spoke = 0; return; }
      // after a cut, one thing after the other: the reply; go up and look; what the others do about it; then the way to the propeller
const swing = () => Math.round(S.modes?.swing?.line_twist_deg || 0);
      const b = [...S.cut].pop(), up = Math.round(V.c) - 2, there = V.c > 1.7 && V.c < 2.3 && S.cut.has(V.bay) && t.settled > 3.5;
      if (climb && S.cut.size && t.cut > 3.6 && V.w > -.2) { climb = 0; if (up > 0) { ui.speak(`Climb up ${['one', 'two', 'three'][up - 1]}. Cylinder ${b + 1} stays dark.`, null, 5); return; } }
      if (pending && S.cut.size && t.cut > 4.2 && (there || t.cut > (seen ? 12 : 16))) { pending = 0; const now = S.num('tc_rpm'), r = rows['cut-one-listen-to-the-turbo']; if (S.cut.size > 1) { const q = S.rowNow().band?.rpm.map(Math.round); ui.speak(`${S.cut.size > 2 ? 'Three' : 'Two'} of my fires are out. ${q ? `I turn somewhere between ${q[0]} and ${q[1]} times a minute.` : `Black smoke, and ${Math.round(S.num('rpm'))} turns a minute.`}`, { claim: q ? 'Our air pressure is not good enough to say it closer. With two cylinders out nobody has printed the speed.' : 'The other eleven get too little air for their fuel. With three cylinders out nobody has printed the speed.', model: { verdict: 'computed', file: 'page/src/physics/cycle.js' } }, 6); return; } if (now > tc * 1.004 && r) { ui.speak('The turbocharger up there whines higher. The others burn more for him.', { ...r, claim: r.claim || text(r) }, 6); return; } if (now < tc * .996) { ui.speak('The others already burn all they may. So I slow down.', { claim: `One cylinder out at this order: ${Math.round(S.num('rpm', 0))} to ${Math.round(S.num('rpm'))} turns a minute. The governor, the part that holds my speed, gives the others more fuel until it may not give more. On the real engine that point lies somewhere between 60 and 90 % load; our model says 90.`, source: { title: 'Operating manual RT-flex96C, running with a cylinder cut out', page: 'printed p. 82' }, model: { verdict: 'computed', file: 'page/src/physics/cycle.js' } }, 5); return; } }
      if (!aft && !pending && t.cut < 150 && S.cut.size && S.load >= .75 && at && V.w > -.2 && t.spoke > 2.5 && (there || t.cut > (seen ? 19 : 32)) && S.tunnel) { aft = true; V.mayRun = true; ui.speak('Now walk towards my propeller. Watch the shaft.', { claim: `With one cylinder out near full load the long shaft to the propeller swings once a turn, close to its own slowest beat${swing() ? `: about ${swing()} degrees each way, ${2 * swing()} from end to end` : ''}.`, model: { verdict: 'computed, first order of the 121 m line with one cylinder cut' }, source: { title: 'Our model of the shaft' } }, 5, true); t.spoke = 0; return; }
      if (!asked && t.cut > 45 && t.cut < 400 && cutBy === 'phone' && S.cut.size && at && t.spoke > 6 && V.w > -.2) { asked = true; ui.speak('Now touch HOURS RUN. Give cylinder ' + (b + 1) + ' half an hour.', rows['cut-cylinder-kept-firing'], 5); t.spoke = 0; return; }
      // the end of the walk: what the shaft does about it
      const cutNow = S.cut.size > 0, deg = swing(), key = cutNow ? 'wind' : 'even'; if (V.w < -.92 && !V.dragging && t.spoke > 1.2 && !said.has(key)) { const w = S.modes?.swing; if (!cutNow) { said.add(key); ui.speak('My shaft turns evenly now. Cut a cylinder, then come back.', null, 5); t.spoke = 0; return; } if (deg >= 1) { said.add(key); t.spoke = 0;
        ui.speak(`Every turn my shaft winds up and lets go: ${deg} ${deg > 1 ? 'degrees' : 'degree'} each way.`, { claim: `The propeller hurries and lags behind the flywheel once a turn, ${deg} degrees to each side, ${2 * deg} in all${w.band?.line_twist_deg ? `. It could be ${Math.round(w.band.line_twist_deg[0])} to ${Math.round(w.band.line_twist_deg[1])} to each side, for a shaft line of 100 to 150 m and more or less drag at the propeller` : ''}. A steady wind-up comes on top.`, model: { verdict: 'computed' }, source: { title: 'Our model of the shaft, two ways' } }, 6); return; } }
      if (V.w < -.92 && !V.dragging && t.spoke > 4 && !said.has('far') && S.tunnel) { said.add('far'); t.spoke = 0; ui.speak(`My propeller is ${Math.round(S.tunnel.x.flange - S.tunnel.x.propeller)} metres further. Here the walk ends.`, null, 5); return; }
      if (t.spoke < 7 || !at) return; const d = S.deg[V.bay], x = { at, deg: d > 180 ? d - 360 : d, slow: V.factor, load: S.load, hours: S.hours, cut: S.cut, cutBy, touched, walked, since: t };
      for (const id in MOMENTS) if (!said.has(id) && rows[id] && MOMENTS[id](x)) { said.add(id); ui.speak(text(rows[id]), rows[id], 0); t.spoke = 0; return; } } };
  return K;
}
