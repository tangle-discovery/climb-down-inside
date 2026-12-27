import { makeEngine } from './state.js';
import { makeScene } from './scene.js';
import { makeView } from './view.js';
import { gasLook, planck } from './light.js';
import { createSound } from './sound/sound.js';
import { makeUI, ORDERS } from './ui.js';
import { makeFaults } from './faults.js';
import { makePresent } from './present.js';
import { makeTunnel } from './tunnel.js';
import { makeMarks } from './marks.js';
import { makeMate } from './mate.js';
import { makeBook } from './book.js';
import { makeFilms, makeScreen, wrap } from './film.js';
import { unlzma } from './lzma.js';
const long = []; try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (long.length < 200) long.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ type: 'longtask', buffered: true }); } catch {}
const t0 = performance.now(), $ = s => document.querySelector(s);
// unpacking runs beside the page, so the still never stops burning. Some browsers let a page opened from disk read no blob: then the bench is hired from a data address, and if that fails too the page unpacks by itself
const work = async (un, t, z) => { const s = atob(t), b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); if (z === 'lz') return un(b).buffer; if (z) return b.buffer; const d = new DecompressionStream('gzip'), w = d.writable.getWriter(); w.write(b).catch(() => {}); w.close().catch(() => {}); return new Response(d.readable).arrayBuffer(); };
const desk = () => { const src = `const un=${unlzma.toString()},work=${work.toString()};onmessage=async e=>{const[i,t,z]=e.data;try{const r=await work(un,t,z);postMessage([i,r],[r])}catch(x){postMessage([i,null,String(x)])}}`, jobs = new Map(), ways = [() => URL.createObjectURL(new Blob([src], { type: 'text/javascript' })), () => 'data:text/javascript;charset=utf-8,' + encodeURIComponent(src)]; let w = null;
  const here = async id => { const j = jobs.get(id); if (j) { jobs.delete(id); j.r(await work(unlzma, j.t, j.z)); } };
  const hire = () => { const way = ways.shift(); w = null; if (!way) { for (const id of [...jobs.keys()]) here(id); return; } try { w = new Worker(way()); } catch { return hire(); } w.onmessage = e => { const [id, b, no] = e.data, j = jobs.get(id); if (!j) return; if (no) return here(id); jobs.delete(id); j.r(b); }; w.onerror = e => { e.preventDefault?.(); hire(); }; for (const [id, j] of jobs) w.postMessage([id, j.t, j.z]); };
  hire(); return (id, raw) => new Promise(r => { const n = $('#' + id); if (!n) return r(null); const j = { t: n.textContent, z: raw || n.dataset.z, r }; jobs.set(id, j); n.remove(); if (w) w.postMessage([id, j.t, j.z]); else here(id); }); };
const unpack = desk();
const nap = ms => new Promise(r => setTimeout(r, ms)), rest = () => new Promise(r => requestAnimationFrame(() => setTimeout(r, 4)));   // let the still breathe between two pieces of work

async function start() {
  await rest(); await nap(120);
  const data = JSON.parse(new TextDecoder().decode(await unpack('data'))); await rest(); const body = document.body.classList;
  // the opening picture turns as soon as its film can play, before the engine behind it is built; it begins on the very frame of the still
  const films = makeFilms(data.film, unpack), kind = innerWidth > innerHeight ? 'wide' : 'tall', calm = matchMedia('(prefers-reduced-motion: reduce)').matches; let turning = null, screen = null;
  if (!calm) films.open(kind).then(async f => { if (!f || body.contains('live')) return; const v = f.v; await f.seek(f.m.crank0); $('#still div').append(v); await v.play().catch(() => {}); const on = () => v.classList.add('on'); v.requestVideoFrameCallback ? v.requestVideoFrameCallback(on) : on(); turning = f; }).catch(() => {});
  const S = makeEngine(data); S.layout = data.layout; S.data = data; const R = { soft: true }, V = makeView(S, R, data), WAKE = window.__wake; await rest();
  // the still answers a hand at once, before the engine behind it is ready
  const pic = $('#still div'), words = $('#first'); const shut = !!data.poster?.bay, IN = shut ? .8 : .004; let near = 0;   // a closed engine with one bay sawn open: you go in through that bay and never see the live engine from outside
  const lean = () => { if (body.contains('live')) return; near += ((shut ? Math.min(1, V.cT * 1.6) : Math.min(1.4, V.cT)) - near) * .3; const c = near; pic.style.transform = `translate(-50%,-50%) translateY(${shut ? 0 : -c * 9}%) scale(${1 + (shut ? 2.2 * c * c + .5 * c : .6 * c)})`; if (V.moved) words.classList.add('off'); requestAnimationFrame(lean); }; lean(); V.lean = lean;
  // a tap on the still steps in at the cylinder that was touched. Until the first touch the picture shows the way by itself: it sinks a hand's width and comes back, and an arrow goes down the ladder under the words
  V.give = x => { let best = null; if (R.cam && !shut) { let d = 1e9; for (let i = 0; i < S.n; i++) { const q = R.cam.position.clone().set(S.X[i], S.H.port_top, 0).project(R.cam), e = Math.abs((q.x * .5 + .5) * innerWidth - x); if (e < d) { d = e; best = i; } } V.w = V.wT = best; } V.go(1, best); V.moved0 = true; };
  { const st = $('#still'), way = $('#way'), t = { duration: 5200, delay: 2500, iterations: Infinity }; if (!calm) { const nod = st.animate([{ transform: 'none', easing: 'ease-in-out' }, { transform: 'translateY(-4%) scale(1.09)', offset: .16, easing: 'ease-in-out' }, { transform: 'none', offset: .36 }, { transform: 'none' }], t), arrow = way.lastElementChild.animate([{ transform: 'none', opacity: 1, easing: 'ease-in-out' }, { transform: 'translateY(66px)', opacity: 1, offset: .16 }, { transform: 'translateY(66px)', opacity: 0, offset: .30 }, { transform: 'none', opacity: 0, offset: .31 }, { transform: 'none', opacity: 1, offset: .40 }, { transform: 'none' }], t);
      const stop = () => { const m = getComputedStyle(st).transform; nod.cancel(); arrow.cancel(); st.animate([{ transform: m }, { transform: 'none' }], { duration: 260, easing: 'ease-out' }); for (const k of ['pointerdown', 'wheel', 'keydown']) removeEventListener(k, stop, true); }; for (const k of ['pointerdown', 'wheel', 'keydown']) addEventListener(k, stop, true); } }
  V.tap = V.give; if (window.__early !== undefined) V.give(window.__early); for (const t of ['pointerup', 'wheel', 'keydown']) removeEventListener(t, window.__hand, true); body.remove('asked');   // a hand that came before the engine could listen has not been forgotten
  const model = await unpack('model'); await rest();
  await document.fonts.load('20px plate').catch(() => {}); try { Object.assign(R, await makeScene($('#c'), S, model, ORDERS, rest)); } catch (e) { body.add('flat'); console.error(e); return; }
  const ui = makeUI(S, R, V, data); S.faults = makeFaults(S, V, ui, data); try { S.book = ui.book = makeBook(S, R, data, ui); } catch (e) { console.error('book', e); } if (WAKE) { S.th = WAKE.deg(); S.pose(); }
  S.reshake(); try { S.tunnel = await makeTunnel(S, R, data, rest); S.tunnel.update(0, V); } catch (e) { console.error('tunnel', e); }
  const mate = makeMate(S, R);
  try { S.marks = await makeMarks(S, R, data, rest); } catch (e) { console.error('marks', e); }
  // the sound shares the computed row it is given; hand it a new one only when load or cut changes
  S.makeSound = () => { const snd = createSound(data.engine); let key = '', row = null; let mum = false; snd.feed = () => { if (mum) return; try { const k = S.load + '/' + S.cut.size; if (k !== key) { key = k; row = S.rowNow(); } snd.update({ t: S.t, theta: S.th, omega: S.rpmNow * Math.PI / 30 * S.slow, slow: 1 / S.slow, height: R.cam.position.y, bay: V.w + 1, cycle: row, firingOrder: S.order, cut: [...S.cut].map(c => c + 1), faults: S.faults.sound }); } catch (e) { mum = true; console.error('sound', e); } }; return snd; };
  const home = V.w, bench = []; let last = performance.now(), ratio = Math.min(devicePixelRatio || 1, 1.75), first = true, lastSize = {};
  const tmp = [0, 0, 0], look = [0, 0, 0, 0];
  function paint(dt) {
    const U = R.U, H = S.H, bay = U.uBay.value, fire = U.uFire.value, hot = U.uHot.value, gas = U.uGas.value, gc = U.uGasC.value, jet = U.uJet.value, tilt = U.uTilt.value, bayNow = V.bay;
    const lift = S.v('valve.lift') / (S.v('valve.lift') > 1 ? 1000 : 1) || .1;
    for (let i = 0; i < S.n; i++) {
      const d = S.deg[i], off = S.cut.has(i), k = i * 4, y = H.crown_rim_tdc - S.s[i];
      bay[k] = S.X[i]; bay[k + 1] = S.s[i]; bay[k + 2] = d * Math.PI / 180; bay[k + 3] = S.at('valve', d, off) * lift; tilt[i * 2] = Math.sin(S.beta[i]); tilt[i * 2 + 1] = Math.cos(S.beta[i]);
      const T = S.at('T', d, off), xb = S.at('xb', d, off), [r, g, b, live] = gasLook(S.at('hrr', d, off) * S.num('rpm') * 6e-6, xb, T, S.at('Tb', d, off), d, look);
      gc[k] = r * 5; gc[k + 1] = g * 5; gc[k + 2] = b * 5; gc[k + 3] = Math.min(1, live * 1.1);
      gas[k] = y + .012; gas[k + 1] = H.liner_top + .16; { const age = d > 200 ? 0 : d; gas[k + 2] = .16 + .30 * Math.min(1, age / 40); gas[k + 3] = Math.min(1, Math.max(0, (age - 22) / 45)); }
      const vol = Math.min(1, .35 + S.s[i] * .9); fire[k] = r * 2.6 * vol; fire[k + 1] = g * 2.6 * vol; fire[k + 2] = b * 2.6 * vol; fire[k + 3] = Math.min(y + .15 + S.s[i] * .35, H.liner_top + .05);
      const Tc = S.crownK(i); planck(Tc, tmp); const seenT = Tc > 780 ? 4 * Math.min(1, (Tc - 780) / 250) / Math.max(tmp[0], 1e-12) : 0; for (let q = 0; q < 3; q++) hot[k + q] = tmp[q] * seenT; hot[k + 3] = Tc;
      const inj = S.at('inj', d, off); let since = 0; if (inj > 0) { while (since < 40 && S.at('inj', d - since, off) > 0) since += .5; } jet[k] = inj > 0 ? Math.min(.62, .11 * Math.sqrt(since / Math.max(20, S.rpm) * 60)) : 0; jet[k + 1] = .10; jet[k + 2] = S.t * 1.7; jet[k + 3] = S.t * 5;
    }
    if (U.uBelow) for (let i = 0; i < S.n; i++) U.uBelow.value[i] = i === S.faults.fire ? .55 + .25 * Math.sin(S.t * 7.3) * Math.sin(S.t * 3.1 + 1) + .2 * Math.sin(S.t * 17) : U.uBelow.value[i] * .97;
    U.uTurn.value = S.th * Math.PI / 180; U.uTime.value = S.t; U.uFall.value = S.t;
    V.update(dt); ui.update(dt); mate?.update(V.mateX, V.c > 3.35 && V.c < 4.6 && V.w > -.3); S.tunnel?.update(dt, V); S.marks?.update(dt, V);
  }
  const P = makePresent(R); let cost = 0, count = 0, still = 0, hold = 0, seen = [0, 0, 0, 0, 0, 0]; if (R.soft) ratio = .5;
  const fit = () => { const w = innerWidth, h = innerHeight; if (w !== lastSize.w || h !== lastSize.h) { lastSize = { w, h }; R.cam.aspect = w / h; P.size(w, h, ratio); } };
  const reveal = () => { if (!first) return; first = false; body.add('live'); words.classList.add('off'); console.info(`first live picture ${Math.round(performance.now() - t0)} ms, ${R.tris()} triangles, ${P.info.calls} calls, ${R.who}`); };
  // has the eye moved since the last frame?
  const moved = () => { const c = R.cam, q = [c.position.x, c.position.y, c.position.z, c.quaternion.x, c.quaternion.y, c.fov], m = q.some((v, i) => Math.abs(v - seen[i]) > 4e-4); seen = q; return m; };
  let waiting = false, refit = false;   // a new size wipes the glass, so it is set just before a picture, never after
  function frame(now) {
    const real = Math.min(.25, Math.max(.001, (now - last) / 1000)); last = now; if (refit) { refit = false; P.ratio(ratio); } fit(); const a = performance.now(); S.step(real, V.slow(real)); if (screen && (V.film || screen.on > 0)) { const b = V.bay, d = screen.film.follow(S.deg[b], S.rpmNow * 6 * V.factor); if (d !== null && screen.on > .02) { S.th += wrap(d - S.deg[b]); S.pose(); } } else if (screen && !screen.film.v.paused) screen.film.v.pause(); screen?.update(real); S.sound?.feed?.();
    if (screen?.on > 0) { paint(real); if (screen.covers) { R.gl.setRenderTarget(null); R.gl.clear(); } else if (screen.opaque && P.again) P.again(); else P.moving(); screen.draw(); still = 0; hold = 0; reveal(); }
    else if (P.drawing) { ui.update(real); if (V.busy() || V.factor > 1 / 45) { paint(real); P.moving(); still = 0; hold = 0; } else if (P.next()) hold = .25; }
    else { paint(real); still = moved() || V.busy() ? 0 : still + real; if (R.soft && V.factor < 1 / 45 && still > .3) { hold -= real; if (hold <= 0) { P.begin(); P.next(); } else ui.update(real); } else { P.moving(); reveal(); } }
    if (!first && V.c <= IN && (shut ? V.cT < .5 : V.cT === 0) && !V.dragging && !V.hold && !V.latch) { first = true; V.moved = false; V.c = V.cT = 0; if (shut) V.w = V.wT = home; near = shut ? .6 : 0; body.remove('live'); waiting = true; requestAnimationFrame(V.lean); WAKE?.again(S.th); }
    cost = performance.now() - a; stats.ms = Math.round(cost);
    bench.push(R.soft ? cost / 1000 : real); if (bench.length > (R.soft ? 3 : 14)) { bench.sort((x, y) => x - y); const m = bench[bench.length >> 1]; bench.length = 0; const top = Math.min(devicePixelRatio || 1, R.soft ? 1 : 1.75), slowAt = R.soft ? .24 : .030, fastAt = R.soft ? .11 : .018, floor = R.soft ? .45 : .6, was = ratio; if (!P.drawing) { if (m > slowAt) ratio = Math.max(floor, ratio * Math.max(.6, Math.sqrt(slowAt * .8 / m))); else if (m < fastAt && ratio < top) ratio = Math.min(top, ratio * 1.15); } if (window.__ratio) ratio = window.__ratio; if (ratio !== was) refit = true; if (!R.soft) R.U.uSteps.value = m > .03 ? 8 : 14; }
    if (window.__stop) return; if (waiting) return void standby(); if (cost > 50) setTimeout(() => requestAnimationFrame(frame), Math.min(120, cost * .35)); else requestAnimationFrame(frame);
  }
  const stats = { ms: 0 };
  // a handle for whoever photographs or tests the page: storey 0 is outside, 1 covers, 2 fire, 3 ports, 4 crosshead, 5 crank; bays and cylinders count from 1
  window.__engine = { S, V, R, P, paint, goto(storey, bay) { V.c = V.cT = storey; if (bay) { V.w = V.wT = bay - 1; } V.moved = true; }, load(x) { S.setLoad(x); S.rpm = S.num('rpm'); S.reshake(); }, hold(on, slow) { V.latch = !!on; V.forceSlow = on ? slow || 0 : 0; }, cut(cyl, on = true) { S.setCut?.(cyl - 1, on); },
    hours(h) { S.setHours?.(h); }, get film() { return { open: turning && +turning.deg().toFixed(1), bay7: screen && [+screen.on.toFixed(2), +screen.film.deg().toFixed(1), V.film, +V.quiet.toFixed(1)] }; }, get ready() { return true; }, theta(deg) { S.th = deg; S.pose(); }, stats: () => ({ calls: P.info.calls, whole: P.wholeCount, triangles: R.tris(), ms: stats.ms, pixelRatio: +ratio.toFixed(2), load: S.load, rpm: +S.rpm.toFixed(1), theta: +(S.th % 360).toFixed(1), storey: +V.c.toFixed(2), bay: V.bay + 1, time: V.factor, renderer: R.who, soft: R.soft, long }) };
  // the still goes on burning, on every machine, and the engine stands ready behind it until a hand asks to climb, walk or hold
  const asked = () => shut ? V.cT > .3 : V.moved || V.cT > .02 || (V.hold || V.latch) && !turning, standby = async () => { waiting = false; let rate = turning ? 1 / 8 : 1 / 200, at = performance.now(); if (turning) { S.th = turning.deg(); S.pose(); } if (turning && !turning.v.isConnected) pic.append(turning.v); if (turning) turning.seek(S.th);
    while (!asked()) { const now = performance.now(), dt = Math.min(.2, (now - at) / 1000); at = now; S.rpm = S.num('rpm'); if (shut && !V.dragging) V.cT *= Math.exp(-dt * 6);
      if (turning) { const own = turning.m.fps * turning.m.degPerFrame / (S.rpm * 6); rate += ((V.hold || V.latch ? own / 4 : own) - rate) * Math.min(1, dt * 3); S.th += S.rpm * 6 * rate * dt; const d = turning.follow(S.th, S.rpm * 6 * rate); if (d !== null) S.th += wrap(d - S.th); } else if (WAKE) S.th = WAKE.deg();
      V.factor = V.slowNow = S.slow = rate; S.rpmNow = S.rpm; S.t += dt * rate; S.pose(); S.sound?.feed?.(); await nap(turning ? 16 : 50); } if (turning) { S.th += wrap(turning.deg() - S.th); turning.v.pause(); } if (shut) { V.c = Math.max(V.c, IN); V.cT = Math.max(V.cT, 1); } last = performance.now(); requestAnimationFrame(frame); };
  fit(); await R.warm(asked);
  // rehearsal: every room is drawn once behind the still, in the visitor's own size, so the first climb has nothing left to prepare
  const G = R.gl.getContext(), done = () => new Promise(r => { const f = G.fenceSync(G.SYNC_GPU_COMMANDS_COMPLETE, 0); G.flush(); const look = () => { const w = G.clientWaitSync(f, 0, 0); if (w === G.TIMEOUT_EXPIRED) setTimeout(look, 12); else { G.deleteSync(f); r(); } }; setTimeout(look, 8); });
  for (const c of shut ? [1, 2, 3, 4, 5, IN, 6] : [1, 2, 3, 4, 5, .5, 6]) { if (asked()) break; V.rehearse = true; V.c = V.cT = Math.min(5, c); if (c > 5) { if (!S.tunnel) continue; V.w = V.wT = -1; } paint(0); P.moving(); V.rehearse = false; V.room = -1; V.c = V.cT = 0; V.lx = V.ly = 0; if (c > 5) V.w = V.wT = home; await done(); await rest(); }
  paint(.001); moved(); standby();
  films.open('bay7').then(f => { if (f) { screen = makeScreen(R, S, V, f); V.canFilm = true; } }).catch(e => console.warn('film', e));
}
start();
