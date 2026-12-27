// The painter's films. One turns the whole engine under the opening picture, one stands where the crosshead passes your face.
// The film's clock is the crank: whatever frame is on the glass, sound, gauges and the live engine stand at that angle.
const wrap = d => ((d + 180) % 360 + 360) % 360 - 180;
export function makeFilms(meta, unpack) {
  const ok = !!document.createElement('video').canPlayType('video/webm; codecs="vp9"');
  // a phone that saves its battery will not play by itself (shy): then the film is leafed through, picture by picture
  const open = async kind => {
    const m = meta?.[kind]; if (!m || !ok) return null; const b = await unpack('film-' + kind, true); if (!b) return null;
    const v = document.createElement('video'); v.muted = v.defaultMuted = v.loop = v.playsInline = v.autoplay = true; v.setAttribute('playsinline', ''); v.preload = 'auto'; v.disableRemotePlayback = true; v.setAttribute('aria-hidden', 'true'); 
    // from a blob, or, where a page opened from disk may not read one, written out in full
    const ready = src => new Promise((r, no) => { for (const e of ['canplay', 'canplaythrough']) v.addEventListener(e, r, { once: true }); v.addEventListener('error', no, { once: true }); setTimeout(no, 20000); v.src = src; });
    try { await ready(URL.createObjectURL(new Blob([b], { type: 'video/webm' }))); } catch { const u = new Uint8Array(b); let s = ''; for (let i = 0; i < u.length; i += 24576) s += btoa(String.fromCharCode(...u.subarray(i, i + 24576))); await ready('data:video/webm;base64,' + s); }
    const perSec = m.fps * m.degPerFrame, turn = m.frames * m.degPerFrame, half = .5 / m.fps, F = { v, m, on: 0, seeking: false,
      deg: () => m.crank0 + v.currentTime * perSec, time: d => ((((d - m.crank0) % turn) + turn) % turn) / perSec,
      seek: d => new Promise(r => { const t = Math.min(F.time(d) + half * .2, v.duration - half * .5); if (Math.abs(v.currentTime - t) < half * .5 && v.readyState > 1) return r(); F.seeking = true; v.addEventListener('seeked', () => { F.seeking = false; r(); }, { once: true }); v.currentTime = t; }),
      // keep to the engine: playing while it turns fast enough for the player, picture by picture when time nearly stands
      follow: (d, degPerSec) => { const rate = degPerSec / perSec; if (rate >= .07) { v.playbackRate = Math.min(16, rate); if (v.paused) { if (!F.shy && !F.asking) { F.asking = true; F.seek(d).then(() => v.play()).catch(() => { F.shy = true; }).finally(() => { F.asking = false; }); return null; } if (F.shy) { if (!F.seeking && Math.abs(wrap(F.deg() - d)) > m.degPerFrame * .75) F.seek(d); return null; } } else if (Math.abs(wrap(F.deg() - d)) > Math.max(12, degPerSec * .35) && !F.seeking) F.seek(d); return F.deg(); } if (!v.paused) v.pause(); if (!F.seeking && Math.abs(wrap(F.deg() - d)) > m.degPerFrame * .75) F.seek(d); return null; } };
    return F; };
  return { open };
}

// The second film is drawn inside the picture, under the things a hand can reach.
export function makeScreen(R, S, V, film) {
  const T = R.THREE, m = film.m, tex = new T.VideoTexture(film.v); tex.colorSpace = T.NoColorSpace; tex.generateMipmaps = false; tex.minFilter = tex.magFilter = T.LinearFilter;
  const u = { t: { value: tex }, on: { value: 0 }, box: { value: new T.Vector4() }, edge: { value: 0 } };
  const quad = new T.Mesh(new T.PlaneGeometry(2, 2), new T.RawShaderMaterial({ glslVersion: T.GLSL3, transparent: true, depthTest: false, depthWrite: false, uniforms: u, vertexShader: 'precision highp float; in vec3 position; uniform vec4 box; out vec2 p; void main(){ p = position.xy * .5 + .5; gl_Position = vec4(position.xy * box.xy + box.zw, 0., 1.); }',
    fragmentShader: 'precision highp float; in vec2 p; out vec4 o; uniform sampler2D t; uniform float on, edge; void main(){ float e = min(p.x, 1. - p.x), a = edge > 0. ? smoothstep(0., edge, e) : 1.; o = vec4(texture(t, p).rgb, on * a); }' })); quad.frustumCulled = false;
  const flat = new T.Scene(), eye = new T.Camera(); flat.add(quad); const reach = /^(stand|rail_(in|out|sign))/;
  const X = { film, on: 0, get covers() { return u.on.value > .995 && innerWidth <= innerHeight * m.size[0] / m.size[1]; }, get opaque() { return u.on.value > .995; },
    update(dt) { u.on.value = X.on = Math.min(1, Math.max(0, X.on + (V.film ? dt / .55 : -dt / .28))); if (X.on > 0) { const a = innerWidth / innerHeight, w = m.size[0] / m.size[1] / a, sway = S.sway(), k = 1 / (Math.tan(m.fov * Math.PI / 360) * .95); u.box.value.set(w * 1.012, 1.012, -sway[0] * k / a, -sway[1] * k); u.edge.value = w < 1 ? .13 : 0; } },
    draw() { if (X.on <= 0) return; const gl = R.gl, keep = gl.autoClear; gl.autoClear = false; gl.setRenderTarget(null); gl.render(flat, eye); gl.clearDepth(); const was = []; for (const o of R.scene.children) { was.push(o.visible); o.visible = o.visible && !!o.reach; } if (R.drops) R.drops.visible = V.c > 3.2; gl.render(R.scene, R.cam); R.scene.children.forEach((o, i) => { o.visible = was[i]; }); gl.autoClear = keep; } };
  for (const k in R.groups) R.groups[k].mesh.reach = reach.test(k); return X;
}
export { wrap };
