// How a frame reaches the glass. A real graphics chip draws scene light into a half float picture, lets the brightest of it bleed a little as a lens does, and prints it as Blender prints the still.
// A software renderer prints inside the surface shader, draws a small picture and stretches it while things move, and when you stand still with time slowed it draws the full picture in strips, a few hundredths of a second each, and shows it when it is whole.
import { PRINT } from './shaders.js';
export function makePresent(R) {
  const { THREE: T, gl, scene, cam } = R, G = gl.getContext(), px = new Uint8Array(4), sync = () => G.readPixels(0, 0, 1, 1, G.RGBA, G.UNSIGNED_BYTE, px);
  const target = (o = {}) => new T.WebGLRenderTarget(4, 4, { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: true, generateMipmaps: false, ...o }); let low = null, full = null;
  const V = 'precision highp float; in vec3 position; out vec2 u; void main(){ u = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }', H0 = 'precision highp float; precision highp sampler3D; in vec2 u; out vec4 o; uniform sampler2D t; uniform vec2 px; ';
  const pass = (f, uniforms = {}, more = {}) => new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: null }, px: { value: new T.Vector2() }, ...uniforms }, vertexShader: V, fragmentShader: H0 + f, ...more });
  const sharp = pass('void main(){ vec3 c = texture(t, u).rgb, b = (texture(t, u + px).rgb + texture(t, u - px).rgb + texture(t, u + vec2(px.x, -px.y)).rgb + texture(t, u + vec2(-px.x, px.y)).rgb) * .25; o = vec4(clamp(c + (c - b) * .35, 0., 1.), 1.); }');
  const quad = new T.Mesh(new T.PlaneGeometry(2, 2), sharp); quad.frustumCulled = false; const flat = new T.Scene(), eye = new T.Camera(); flat.add(quad);
  const draw = (m, src, to) => { quad.material = m; if (src) { m.uniforms.t.value = src.texture; m.uniforms.px.value.set(1 / src.width, 1 / src.height); } gl.setRenderTarget(to); gl.render(flat, eye); };
  const hdr = !R.soft && !R.direct; let big = null, chain = [];
  const down = pass('uniform float k; void main(){ vec3 a = max(texture(t, u + px).rgb, 0.), b = max(texture(t, u - px).rgb, 0.), c = max(texture(t, u + vec2(px.x, -px.y)).rgb, 0.), d = max(texture(t, u + vec2(-px.x, px.y)).rgb, 0.), s = min((a + b + c + d) * .25, vec3(60.)); if (k > 0.) { float m = max(s.r, max(s.g, s.b)); s *= max(0., m - k) / max(m, 1e-4); } o = vec4(s, 1.); }', { k: { value: 0 } });
  const up = pass('void main(){ vec2 d = px * .9; vec3 s = texture(t, u).rgb * 4.; s += (texture(t, u + vec2(d.x, 0.)).rgb + texture(t, u - vec2(d.x, 0.)).rgb + texture(t, u + vec2(0., d.y)).rgb + texture(t, u - vec2(0., d.y)).rgb) * 2. + texture(t, u + d).rgb + texture(t, u - d).rgb + texture(t, u + vec2(d.x, -d.y)).rgb + texture(t, u + vec2(-d.x, d.y)).rgb; o = vec4(s / 16. * .85, 1.); }', {}, { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, transparent: true });
  const last = pass(`${PRINT} uniform sampler2D glow; uniform float amount; void main(){ vec3 c = max(texture(t, u).rgb + texture(glow, u).rgb * amount, 0.); float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5; o = vec4(print(c) + n / 255., 1.); }`, { uLut: R.U.uLut, uExposure: R.U.uExposure, uLift: R.U.uLift, glow: { value: null }, amount: { value: .030 } });
  let shown = null, W = 0, H = 0, strip = 0, strips = 0, perPixel = 1.4e-3, info = { calls: 0 };
  const fit = ratio => { if (!hdr) return; big ||= target({ type: T.HalfFloatType, samples: 4 }); const w = Math.max(2, Math.floor(W * ratio)), h = Math.max(2, Math.floor(H * ratio)); big.setSize(w, h); chain.length || (chain = [0, 1, 2, 3, 4, 5].map(() => target({ type: T.HalfFloatType, depthBuffer: false }))); chain.forEach((c, i) => c.setSize(Math.max(2, w >> i + 1), Math.max(2, h >> i + 1))); };
  const U = R.U, over = () => { U.uGlass.value = 1; gl.setRenderTarget(null); R.over?.(); };
  const P = { info, wholeCount: 0, get drawing() { return strips > 0; },
    size(w, h, ratio) { W = w; H = h; gl.setPixelRatio(R.soft ? 1 : ratio); gl.setSize(w, h, false); if (R.soft) { low ||= target(); full ||= target(); full.setSize(w, h); low.setSize(Math.round(w * ratio), Math.round(h * ratio)); } else fit(ratio); strips = 0; },
    ratio(ratio) { if (R.soft) low.setSize(Math.round(W * ratio), Math.round(H * ratio)); else { gl.setPixelRatio(ratio); gl.setSize(W, H, false); fit(ratio); } },
    moving() { strips = 0; U.uGlass.value = hdr ? 0 : 1; if (R.covered) return over(); R.before?.(big ? big.width : gl.domElement.width, big ? big.height : gl.domElement.height);
      if (hdr) { gl.setRenderTarget(big); gl.render(scene, cam); info.calls = gl.info.render.calls + (R.extra || 0); down.uniforms.k.value = 1.2; draw(down, big, chain[0]); down.uniforms.k.value = 0; for (let i = 1; i < 6; i++) draw(down, chain[i - 1], chain[i]); gl.autoClear = false; for (let i = 5; i > 0; i--) draw(up, chain[i], chain[i - 1]); gl.autoClear = true; last.uniforms.glow.value = chain[0].texture; draw(last, big, null); return over(); }
      if (!R.soft) { gl.setRenderTarget(null); gl.render(scene, cam); info.calls = gl.info.render.calls; return over(); }
      low.scissorTest = false; low.viewport.set(0, 0, low.width, low.height); gl.setRenderTarget(low); gl.render(scene, cam); info.calls = gl.info.render.calls; shown = low; draw(sharp, low, null); over(); sync(); },
    // the last picture once more, without drawing the engine again
    again() { if (R.soft && shown) { draw(sharp, shown, null); over(); } else P.moving(); },
    begin() { strips = Math.max(1, Math.min(40, Math.ceil(W * H * perPixel / 130))); strip = 0; R.before?.(W, H); },
    // one strip; true when the whole picture has been shown
    next() { const y0 = Math.floor(H * strip / strips), y1 = Math.floor(H * (strip + 1) / strips), t = performance.now(); full.scissorTest = true; full.scissor.set(0, H - y1, W, y1 - y0); full.viewport.set(0, 0, W, H); gl.setRenderTarget(full); gl.render(scene, cam); info.calls = gl.info.render.calls; sync(); perPixel += ((performance.now() - t) / (W * (y1 - y0)) - perPixel) * .3; if (++strip < strips) return false; strips = 0; shown = full; draw(sharp, full, null); over(); P.wholeCount++; return true; } };
  return P;
}
