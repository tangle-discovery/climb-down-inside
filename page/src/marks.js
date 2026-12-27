// Small signs that stand in the scene before anybody speaks: the chisel line across the shrunk joint, the one cold drain pipe.
// Each belongs to a row of frontier.jsonl (field "met"). Metres, page axes. Sizes from engine.json.
import * as THREE from 'three';
import { Mesh } from './props.js';
import { MAT } from './mats.js';
import { PRINT } from './shaders.js';

export async function makeMarks(S, R, data, rest = async () => {}) {
  const v = S.v, H = S.H, group = new THREE.Group(), bays = S.X.map((x, i) => [x, i]), list = []; group.matrixAutoUpdate = false; R.scene.add(group);
  const ink = { uLut: R.U.uLut, uExposure: R.U.uExposure, uGlass: R.U.uGlass }, TONE = `precision highp sampler3D;\n${PRINT}vec3 tone(vec3 c){ return uGlass > .5 ? print(c) : c; }\n`;   // same print as the engine's surfaces
  const row = id => (data.frontier || []).find(r => r.id === id) || null;

  // The journal goes right through the web, so its round end lies flush in the inner face, under the crankpin. The surveyor's line crosses that joint: half on the web, half on the journal.
  const rj = v('geometry.main_journal_diameter') / 2, face = v('crank.pin_length') / 2000, phi = Math.PI / 2, half = rj * .30, wl = v('marks.chisel_line_width') / 2, wp = v('marks.chisel_paint_width') / 2, joint = [];
  { const g = new Mesh(), one = [1, 1, 1];
    for (const e of [-1, 1]) { const x = e * (face - .0012), nx = -e, P = (r, t, a, d = 0) => { const c = Math.cos(a), s = Math.sin(a); return [x + nx * d, c * r - s * t, s * r + c * t]; }, q = (a, b, c, d, m) => { const s = [a, b, c, d].map(p => g.v(p, [nx, 0, 0], m, one)); g.i.push(s[0], s[1], s[2], s[0], s[2], s[3]); };
      const n = 72; for (let k = 0; k < n; k++) { const a = k / n * 6.28319, b = (k + 1) / n * 6.28319; q(P(rj - .0025, 0, a), P(rj + .0025, 0, a), P(rj + .0025, 0, b), P(rj - .0025, 0, b), MAT.rubber); }   // the joint itself
      const patch = (r, w, d, m) => q(P(rj - r, -w, phi, d), P(rj + r, -w, phi, d), P(rj + r, w, phi, d), P(rj - r, w, phi, d), m); patch(half * 1.25, wp * 2.6, .0008, MAT.rubber); patch(half * 1.1, wp, .0012, MAT.enamel);   // a black patch and a white stripe, so it is found again from the crank room
      patch(half, wl, .0016, MAT.rubber); q(P(rj - .003, -wp, phi, .0015), P(rj + .003, -wp, phi, .0015), P(rj + .003, wp, phi, .0015), P(rj - .003, wp, phi, .0015), MAT.rubber); }   // the line, and the joint under it
    R.addGroup('mark_chisel', R.raw(g), 3, bays); joint.push(rj); }
  await rest();

  // Piston underside drains: one pipe a cylinder, out of the floor under the piston and down on the side where you stand. Warm oil has browned the paint on all of them but one.
  const d = v('marks.drain_pipe_diameter') / 2, own = Math.min(S.n, v('marks.cold_drain_cylinder')) - 1, y0 = H.gland_top + .22, xp = -.40, path = [[xp, y0, -.06], [xp, y0, .10], [xp, y0 - .03, .19], [xp, y0 - .12, .23], [xp, H.column_top - .5, .23]];
  const pipe = m => { const g = new Mesh(); g.tube(path, d, m, 14); g.tube([[xp, y0, -.02], [xp, y0, .02]], d * 1.9, MAT.turned, 14); for (let k = 0; k < 4; k++) { const a = (k + .5) / 4 * 6.28319; g.tube([[xp + Math.cos(a) * d * 1.5, y0 + Math.sin(a) * d * 1.5, .02], [xp + Math.cos(a) * d * 1.5, y0 + Math.sin(a) * d * 1.5, .034]], d * .24, MAT.turned, 6); } g.tube([[xp, y0 - .26, .23], [xp, y0 - .30, .23]], d * 1.35, MAT.brass, 12); return g; };
  R.addGroup('mark_drain', R.raw(pipe(MAT.hotvalve)), 9, bays); R.addGroup('mark_drain_cold', R.raw(pipe(MAT.green)), 9, bays);
  // S.faults.cold says which one is blocked, -1 none; before faults.js has spoken the assumed one from engine.json
  let cold = NaN; const sort = () => { const c = S.faults?.cold ?? own; if (c === cold) return; cold = c; R.groups.mark_drain.places = bays.filter(b => b[1] !== c); R.groups.mark_drain_cold.places = bays.filter(b => b[1] === c); }; sort();
  // the warmth under a hand: a sleeve over the pipe in front of you, lit only where the hand is
  const U = { ...ink, uX: { value: 0 }, uPalm: { value: new THREE.Vector4() } }, sleeve = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(path.slice(1).map(p => new THREE.Vector3(...p))), 48, d * 1.03, 14), new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'precision highp float; in vec3 position, normal; uniform mat4 viewMatrix, projectionMatrix; uniform float uX; out vec3 vP, vN; void main(){ vP = position + vec3(uX, 0., 0.); vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.); }',
    fragmentShader: 'precision highp float;' + TONE + 'in vec3 vP, vN; uniform vec4 uPalm; uniform vec3 cameraPosition; out vec4 frag; void main(){ vec3 d = vP - uPalm.xyz; float g = exp(-dot(d, d) * 70.) * uPalm.w, f = max(dot(normalize(vN), normalize(cameraPosition - vP)), 0.); vec3 e = vec3(.62, .17, .035) * g * (.35 + .65 * f); frag = vec4(uGlass > .5 ? max(print(e) - print(vec3(0.)), vec3(0.)) : e, 1.); }' }));
  sleeve.frustumCulled = false; sleeve.matrixAutoUpdate = false; sleeve.visible = false; group.add(sleeve);
  await rest();
  // A dial thermometer on every exhaust branch, 0 to 600 C, red mark at the maker's alarm. The needle shows S.faults.exhaustC.
  const q = v('marks.thermometer_diameter') / 2, C0 = 0, C1 = 600, tx = .50, ty = H.cover_top + .98, tz = -.42, tilt = -.30, ang = c => (-135 + 270 * Math.min(1, Math.max(0, (c - C0) / (C1 - C0)))) * Math.PI / 180;
  // drawn flat facing z, then leaned back towards the eye
  const lean = (x, y, z) => [tx + x, ty + y * Math.cos(tilt) - z * Math.sin(tilt), tz + y * Math.sin(tilt) + z * Math.cos(tilt)], up = [0, -Math.sin(tilt), Math.cos(tilt)];
  { const g = new Mesh(), disc = (rad, z, m) => { const c = g.v(lean(0, 0, z), up, m), n = 32; let o = 0; for (let k = 0; k <= n; k++) { const t = k / n * 6.28319, i = g.v(lean(Math.sin(t) * rad, Math.cos(t) * rad, z), up, m); if (k) g.i.push(c, i, o); o = i; } }, tick = (t, r0, r1, w, m) => { const s = Math.sin(t), c = Math.cos(t), P = (rad, e) => g.v(lean(s * rad + c * e, c * rad - s * e, .010), up, m, [1, 1, 1]), a = [P(r0, -w), P(r0, w), P(r1, w), P(r1, -w)]; g.i.push(a[0], a[1], a[2], a[0], a[2], a[3]); };
    const n = 32; for (const [r0, z0, r1, z1, nr] of [[q, -.05, q, .022, 1], [q, .022, q * .90, .022, 0], [q * .90, .022, q * .90, .008, -1]]) for (let k = 0; k < n; k++) { const a = k / n * 6.28319, b = (k + 1) / n * 6.28319, P = (rad, z, t) => { const w = nr ? lean(Math.sin(t) * nr, Math.cos(t) * nr, 0).map((e, j) => e - [tx, ty, tz][j]) : up; return g.v(lean(Math.sin(t) * rad, Math.cos(t) * rad, z), w, MAT.brass); }, c = [P(r0, z0, a), P(r1, z1, a), P(r1, z1, b), P(r0, z0, b)]; g.i.push(c[0], c[1], c[2], c[0], c[2], c[3]); }
    disc(q * .92, .008, MAT.enamel); disc(q, -.05, MAT.brass); for (let c = C0; c <= C1; c += 50) tick(ang(c), q * (c % 100 ? .74 : .66), q * .84, q * (c % 100 ? .010 : .020), MAT.rubber); tick(ang(v('faults.exhaust_alarm')), q * .56, q * .88, q * .034, MAT.redlead);
    g.tube([lean(0, 0, -.05), lean(0, -.02, -.16), [tx - .10, ty - .16, tz - .16]], .016, MAT.turned, 8); R.addGroup('mark_thermo', R.raw(g), 9, bays); }
  // the needles: one small mesh, an angle for each cylinder
  const nd = new THREE.InstancedBufferGeometry(), at = new THREE.InstancedBufferAttribute(new Float32Array(S.n * 2), 2); nd.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-q * .035, -q * .16, 0, q * .035, -q * .16, 0, q * .006, q * .80, 0, -q * .006, q * .80, 0, ...Array.from({ length: 12 }, (_, k) => [Math.cos(k / 12 * 6.28319) * q * .09, Math.sin(k / 12 * 6.28319) * q * .09, .001]).flat()]), 3)); nd.setIndex([0, 1, 2, 0, 2, 3, ...Array.from({ length: 10 }, (_, k) => [4, 5 + k, 6 + k]).flat()]); nd.setAttribute('iA', at); nd.instanceCount = S.n; S.X.forEach((x, i) => { at.array[i * 2] = x; });
  const needle = new THREE.Mesh(nd, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { ...ink, uO: { value: new THREE.Vector3(tx, ty, tz) }, uT: { value: tilt } }, vertexShader: 'precision highp float; in vec3 position; in vec2 iA; uniform mat4 viewMatrix, projectionMatrix; uniform vec3 uO; uniform float uT; void main(){ float s = sin(iA.y), c = cos(iA.y), y = position.y * c - position.x * s, z = .014 + position.z; vec3 p = vec3(position.x * c + position.y * s, y * cos(uT) - z * sin(uT), y * sin(uT) + z * cos(uT)); gl_Position = projectionMatrix * viewMatrix * vec4(p + uO + vec3(iA.x, 0., 0.), 1.); }', fragmentShader: 'precision highp float;' + TONE + 'out vec4 frag; void main(){ frag = vec4(tone(vec3(.012, .011, .010)), 1.); }' })); needle.frustumCulled = false; needle.matrixAutoUpdate = false; group.add(needle);
  S.X.forEach((x, i) => list.push({ id: 'cut-cylinder-kept-firing', cyl: i + 1, at: [x + tx, ty, tz], row: row('cut-cylinder-kept-firing') }));
  // A fire under a piston cooks the red paint on the iron round it: brown, then blisters, then char. S.faults.blister says how far. Laid over the cut face by multiplying what is there, so it takes the light that falls on it.
  // Where the cut face is comes from the iron itself: the jacket's triangles are sliced at the cut and counted in and out along every line of a small picture.
  const pitch = S.X.length > 1 ? S.X[1] - S.X[0] : 1.68, ya = H.column_top - .05, yb = H.liner_collar || H.port_top + 1.2, face0 = (() => { const g = R.groups.top?.mesh, W = 256, Q = 384; if (!g) return null; const A = g.geometry.attributes.aPos.array, I = g.geometry.index.array, lo = g.material.uniforms.uLo.value.toArray(), sz = g.material.uniforms.uSize.value.toArray(), w = new Int8Array(Q * (W + 1)), P = (i, k) => A[i * 4 + k] / 65535 * sz[k] + lo[k], cut = .0003;
    for (let t = 0; t < I.length; t += 3) { const z = [P(I[t], 2) - cut, P(I[t + 1], 2) - cut, P(I[t + 2], 2) - cut]; if (z[0] > 0 === z[1] > 0 && z[1] > 0 === z[2] > 0) continue; const T = [0, 1, 2].map(j => [P(I[t + j], 0), P(I[t + j], 1)]), nx = (T[1][1] - T[0][1]) * (z[2] - z[0]) - (z[1] - z[0]) * (T[2][1] - T[0][1]), e = [];
      for (let j = 0; j < 3; j++) { const k = (j + 1) % 3; if (z[j] > 0 !== z[k] > 0) { const f = z[j] / (z[j] - z[k]); e.push([T[j][0] + f * (T[k][0] - T[j][0]), ((T[j][1] + f * (T[k][1] - T[j][1])) - ya) / (yb - ya) * Q - .5]); } }
      if (e[0][1] > e[1][1]) e.reverse(); for (let r = Math.max(0, Math.ceil(e[0][1])), end = Math.min(Q, Math.ceil(e[1][1])); r < end; r++) { const x = e[0][0] + (r - e[0][1]) / (e[1][1] - e[0][1]) * (e[1][0] - e[0][0]); w[r * (W + 1) + Math.min(W, Math.max(0, Math.ceil((x / pitch + .5) * W - .5)))] += nx < 0 ? 1 : -1; } }
    const o = new Uint8Array(W * Q); for (let r = 0; r < Q; r++) for (let c = 0, n = 0; c < W; c++) { n += w[r * (W + 1) + c]; o[r * W + c] = n > 0 ? 255 : 0; } const tex = new THREE.DataTexture(o, W, Q, THREE.RedFormat); tex.wrapS = THREE.RepeatWrapping; tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.needsUpdate = true; return tex; })();
  const bg = new THREE.InstancedBufferGeometry(), burn = new THREE.InstancedBufferAttribute(new Float32Array(S.n * 4), 4), next = (i, j) => S.X[j] !== undefined && Math.abs(Math.abs(S.X[j] - S.X[i]) - pitch) < .01 ? .8 : .5; bg.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0]), 3)); bg.setIndex([0, 1, 2, 0, 2, 3]); bg.setAttribute('iB', burn); bg.instanceCount = 0;
  const paint = new THREE.Mesh(bg, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.SrcColorFactor, defines: { RICH: R.soft ? 0 : 1 }, uniforms: { uGlass: R.U.uGlass, uNoise: R.U.uNoise, uFace: { value: face0 }, uY: { value: new THREE.Vector4(ya, yb, H.gland_top, H.port_bottom) }, uW: { value: new THREE.Vector2(pitch, v('geometry.bore') / 2) } },
    vertexShader: 'precision highp float; in vec3 position; in vec4 iB; uniform mat4 viewMatrix, projectionMatrix; uniform vec4 uY; uniform vec2 uW; out vec2 vP; flat out vec2 vB; void main(){ vP = vec2(mix(-iB.z, iB.w, position.x) * uW.x, mix(uY.x, uY.y, position.y)); vB = iB.xy; gl_Position = projectionMatrix * viewMatrix * vec4(vP.x + iB.x, vP.y, .002, 1.); }',
    fragmentShader: `precision highp float; precision highp sampler3D; in vec2 vP; flat in vec2 vB; uniform float uGlass; uniform sampler3D uNoise; uniform sampler2D uFace; uniform vec4 uY; uniform vec2 uW; out vec4 frag;
      vec2 h2(vec2 p){ p = fract(p * vec2(.1031, .1030)); p += dot(p, p.yx + 33.33); return fract((p.xx + p.yx) * p.yx); }
      vec4 bubbles(vec2 p, float size, float grown){ p /= size; vec2 c = floor(p); vec4 best = vec4(0.); for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { vec2 g = c + vec2(i, j), r = h2(g + size * 700.), q = p - g - .2 - .6 * r; float rad = step(fract(r.x * 7.3 + r.y * 3.1), .55) * (.14 + .50 * r.y * r.y) * smoothstep(r.x * .8, r.x * .8 + .25, grown), d = length(q) / max(rad, 1e-3); if (d < 1.12 && 1.12 - d > best.w) best = vec4(q / max(rad, 1e-3) * d, r.x, 1.12 - d); } return best; }   // slope, which one, how deep inside
      void main(){ float on = smoothstep(.45, .6, texture(uFace, vec2(vP.x / uW.x + .5, (vP.y - uY.x) / (uY.y - uY.x))).r); if (on < .01) discard;
        vec3 q = vec3(vP + vB.x * .7, .37); float a = texture(uNoise, q * .93).r, b = texture(uNoise, q * 5.1).r; vec2 mid = vec2(0., (uY.z + uY.w) * .5), d2 = abs(vP - mid) - vec2(uW.y, (uY.w - uY.z) * .5); float d = length(max(d2, 0.) * vec2(.70, vP.y > mid.y ? .62 : 1.));
        float h = vB.y * 1.5 - d / .42 + (a - .5) * 1.1 + (b - .5) * .25; if (h < -.35) discard;
        float brown = smoothstep(-.35, .30, h), black = smoothstep(.15, .75, h), up = smoothstep(-.05, .6, h); vec3 f = mix(vec3(1.), vec3(.40, .52, .46), brown); f = mix(f, vec3(.055, .075, .080) * (.75 + .5 * b), black);
        float crack = 1.;
#if RICH
        vec2 w = vP + (texture(uNoise, q * 2.3).gb - .5) * .055 + (texture(uNoise, q * 9.).gb - .5) * .012; vec4 k = bubbles(w, .085, up); if (k.w < .03) k = bubbles(w + .31, .034, up * .95);
        vec4 n = texture(uNoise, q * vec3(7., 3.6, 1.)); crack = mix(1., smoothstep(.0, .055, abs(n.g - .5)), black * smoothstep(.3, .7, n.r + a - .4)); f *= mix(1., .55 + 1.1 * texture(uNoise, q * 14.).r, brown * .8);
#else
        vec4 k = bubbles(vP, .070, up);
#endif
        f *= mix(.35, 1., crack);      // char splits as it cools
        if (k.w > 0.) { float lit = dot(k.xy, vec2(-.55, .83)), rim = smoothstep(.10, .0, k.w); f *= 1. + 1.1 * lit * (1. - rim) * (1. - .35 * black); f *= mix(1., .55, rim); f *= 1. + 1.3 * smoothstep(.45, .8, lit) * (1. - rim);
          if (k.z > .60 && k.z < .78) { float open = smoothstep(.30, .36, k.w + (b - .5) * .25); f = mix(f, vec3(.17, .26, .27) * (.7 + .6 * b), open); f *= 1. - .6 * smoothstep(.09, .0, abs(k.w + (b - .5) * .25 - .32)); } }      // some have burst: dull iron in a ragged black ring
        f = mix(vec3(1.), max(f, 0.), on); frag = vec4(.5 * (uGlass > .5 ? pow(f, vec3(.4545)) : f), 1.); }` })); paint.frustumCulled = false; paint.matrixAutoUpdate = false; paint.renderOrder = 1; paint.visible = false; group.add(paint);
  const scorch = () => { let k = 0; const b = S.faults?.blister; if (b && face0) for (let i = 0; i < S.n; i++) if (b[i] > .01) { burn.array.set([S.X[i], b[i], next(i, i - 1), next(i, i + 1)], k * 4); k++; } if (k) burn.needsUpdate = true; bg.instanceCount = k; return k > 0; };
  await rest();
  // What settles on the liner wall. analysis/liner.py gives, for each load and depth, how many kelvin the wall lies under the dew point of the acid and of plain water (0.5 % sulphur, worst moment of the turn).
  // Where the acid settles the bore is stained like tea, with a tide mark at its edge; where water settles too it runs dull and beaded. Pull the telegraph back and watch the clean iron shrink.
  const table = data.dew && Object.entries(data.dew).map(([l, r]) => [+l, r]).sort((p, q) => p[0] - q[0]), DEEP = 8, rb = v('geometry.bore') / 2 - .003, ring0 = H.liner_top - (v('liner.top_ring_line') || .09 * v('geometry.stroke') * 1000) / 1000, wet = { value: new Float32Array(DEEP * 2) };
  const wg = new THREE.InstancedBufferGeometry(), wAt = new THREE.InstancedBufferAttribute(new Float32Array(S.n), 1), stain = new THREE.Mesh(wg, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.SrcColorFactor, defines: { RICH: R.soft ? 0 : 1 }, uniforms: { uGlass: R.U.uGlass, uNoise: R.U.uNoise, uWetK: wet, uB: { value: new THREE.Vector3(rb, ring0, v('geometry.stroke')) } },
    vertexShader: 'precision highp float; in vec3 position; in float iX; uniform mat4 viewMatrix, projectionMatrix; uniform vec3 uB; out vec3 vP; void main(){ float a = 3.14159 * position.x; vP = vec3(-cos(a) * uB.x, uB.y - position.y * uB.z, -sin(a) * uB.x); gl_Position = projectionMatrix * viewMatrix * vec4(vP + vec3(iX, 0., 0.), 1.); vP.x += iX * 3.7; }',
    fragmentShader: `precision highp float; precision highp sampler3D; in vec3 vP; uniform float uGlass, uWetK[${DEEP * 2}]; uniform sampler3D uNoise; uniform vec3 uB; out vec4 frag;
      void main(){ float k = clamp((uB.y - vP.y) / uB.z * 10., 0., ${DEEP - 1}.), f = fract(k); int i = int(min(k, ${DEEP - 2}.)); if (k >= ${DEEP - 1}.) f = 1.; float a = texture(uNoise, vP * .9).r - .5, run = texture(uNoise, vec3(vP.x * 1.7, vP.y * .16, vP.z * 1.7)).r - .5;
        float acid = mix(uWetK[i], uWetK[i + 1], f) + a * 14. + run * 16., water = mix(uWetK[i + ${DEEP}], uWetK[i + ${DEEP + 1}], f) + a * 8. + run * 10.;
        float on = smoothstep(-2.5, 2.5, acid), tide = on * smoothstep(11., 1., acid), w = smoothstep(-1.5, 1.5, water); if (on + w < .01) discard;
        vec3 c = mix(vec3(1.), vec3(.60, .36, .17) * (1. + run * .9), on * .85); c *= 1. - .55 * tide; c = mix(c, vec3(.36, .38, .36) * (1. + run), w);
#if RICH
        vec2 q = vec2(vP.x + vP.z * 1.7, vP.y) / .021; vec2 g = floor(q); vec2 r = fract(vec2(sin(dot(g, vec2(12.99, 78.23))), sin(dot(g, vec2(39.35, 11.13)))) * 43758.5); vec2 d = fract(q) - .3 - .4 * r; float R0 = .10 + .18 * r.y * r.x, e = length(d * vec2(1., .8)) / R0; if (w > 0. && r.x > .45) { float in1 = smoothstep(1.1, .9, e); c = mix(c, c * (1. + 1.9 * clamp(-d.y / R0, -.45, 1.)), in1 * w); }      // beads, lit from under as drops are
#endif
        float end = smoothstep(${DEEP - 1}., ${DEEP - 1.6}, k); c = mix(vec3(1.), max(c, 0.), end); frag = vec4(.5 * (uGlass > .5 ? pow(c, vec3(.4545)) : c), 1.); }` }));
  { const N = 36, pos = [], idx = []; for (let k = 0; k <= N; k++) { pos.push(k / N, 0, 0, k / N, .1 * (DEEP - 1), 0); if (k) idx.push(2 * k - 2, 2 * k - 1, 2 * k, 2 * k, 2 * k - 1, 2 * k + 1); } wg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3)); wg.setIndex(idx); wg.setAttribute('iX', wAt); wg.instanceCount = 0; }
  stain.frustumCulled = false; stain.matrixAutoUpdate = false; stain.renderOrder = 1; stain.visible = false; group.add(stain); let set = false;
  const settle = dt => { if (!table) return false; const L = S.load; let j = 0; while (j < table.length - 2 && table[j + 1][0] < L) j++; const [l0, r0] = table[j], [l1, r1] = table[j + 1], f = Math.min(1, Math.max(0, (L - l0) / (l1 - l0))), go = set ? 1 - Math.exp(-dt / 1.6) : 1; set = true;   // the stain follows the load in a few seconds; the real wall takes minutes
    for (let i = 0; i < DEEP; i++) for (const c of [0, 1]) { const u = (r0[i]?.[2 + c] ?? -99) * (1 - f) + (r1[i]?.[2 + c] ?? -99) * f, k = i + c * DEEP; wet.value[k] += (u - wet.value[k]) * go; }
    let n = 0; const x = R.cam.position.x; S.X.forEach((X, i) => { if (!S.cut.has(i) && X > x - 2 && X < x + 7) wAt.array[n++] = X; }); wAt.needsUpdate = true; wg.instanceCount = n; return n > 0; };
  await rest();
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), a = new THREE.Vector3(), b = new THREE.Vector3(), p = new THREE.Vector3(), best = new THREE.Vector3(); let warm = 0;
  S.X.forEach((x, i) => list.push({ id: 'cold-drain-pipe', cyl: i + 1, at: [x + xp, y0 - .28, .23], row: row('cold-drain-pipe') }));
  const chisel = i => { const t = S.deg[i] * Math.PI / 180 + phi; return [S.X[i] - face, Math.cos(t) * rj, Math.sin(t) * rj]; };
  S.X.forEach((x, i) => list.push({ id: 'frozen-back-into-line', cyl: i + 1, get at() { return chisel(i); }, row: row('frozen-back-into-line') }));

  return { group, list, touch: x => list.filter(m => Math.hypot(m.at[0] - x[0], m.at[1] - x[1], m.at[2] - x[2]) < .22)[0] || null, get cold() { return cold + 1; },
    update(dt, V) {
      sort(); { const g = R.groups.mark_drain_cold; g.places.forEach(([x, i], k) => { g.at.array[k * 2] = x; g.at.array[k * 2 + 1] = i; }); g.at.needsUpdate = true; g.mesh.geometry.instanceCount = g.places.length; const x = R.cam.position.x; g.mesh.visible = g.places.some(b => b[0] > x - 3 && b[0] < x + 12); }   // scene.js leaves groups of one alone
      for (const [k, a, b] of [['mark_chisel', 3.4, 9], ['mark_drain', 2.1, 4.6], ['mark_drain_cold', 2.1, 4.6], ['mark_thermo', .6, 2.2]]) if (V.c < a || V.c > b || V.w < -.6) R.groups[k].mesh.visible = false;   // only where they can be seen
      needle.visible = V.c > .6 && V.c < 2.2; if (needle.visible) { const T = S.faults?.exhaustC, base = S.num('texh_K') - 273.15; for (let i = 0; i < S.n; i++) at.array[i * 2 + 1] = ang(T ? T[i] : base); at.needsUpdate = true; }
      stain.visible = V.c > 1.4 && V.c < 3.4 && settle(dt);
      paint.visible = V.c > .6 && V.c < 4.6 && R.U.uCut.value.y === 0 && scorch();
      const near = V.c > 2.4 && V.c < 3.6; let want = 0; sleeve.visible = near;
      if (near) { ndc.set(V.lookX, -V.lookY); ray.setFromCamera(ndc, R.cam); let far = 1e9, bay = V.bay; for (let i = Math.max(0, V.bay - 1); i <= Math.min(S.n - 1, V.bay + 1); i++) for (let k = 1; k + 1 < path.length; k++) { a.set(S.X[i] + path[k][0], path[k][1], path[k][2]); b.set(S.X[i] + path[k + 1][0], path[k + 1][1], path[k + 1][2]); const q = ray.ray.distanceSqToSegment(a, b, null, p); if (q < far) { far = q; best.copy(p); bay = i; } }
        if (far < .0081) { if (bay !== cold) want = 1; U.uX.value = S.X[bay]; if (bay !== this.bay) { warm = 0; this.bay = bay; } U.uPalm.value.set(best.x, best.y, best.z, warm); } }
      warm += (want - warm) * (1 - Math.exp(-dt / (want ? .7 : .4))); U.uPalm.value.w = warm; } };
}
