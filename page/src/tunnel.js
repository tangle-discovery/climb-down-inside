// The shaft tunnel: from the engine's output flange through the watertight bulkhead to the stern, on the port side a walkway.
// Page axes, metres. The propeller end is minus x. Sizes come from engine.json (tunnel.*, shaft.*), motion from shake.js.
import * as THREE from 'three';
import { Mesh } from './props.js';
import { MAT, matA, matB, matC } from './mats.js';
import { PRINT } from './shaders.js';
const RAD = Math.PI / 180, WATER = 90, CHALKED = 91, NODES = 9, NM = matA.length / 4;

const vert = /* glsl */`
#if CLIP
#extension GL_ANGLE_clip_cull_distance : require
#endif
precision highp float; precision highp int;
in vec3 position, normal; in vec2 aMat; in float iX;
uniform mat4 viewMatrix, projectionMatrix; uniform float uTurnE, uSpin, uTwist[${NODES}]; uniform vec2 uEnds; uniform vec4 uHandM; uniform vec3 uDrag; uniform vec4 uMatA[${NM}], uMatB[${NM}], uMatC[${NM}];
out vec3 vP, vN, vL; flat out vec4 vA, vB, vC; flat out int vM; out float vAO;
void main(){ vec3 p = position, n = normal; p.x += iX; vL = p; vM = int(aMat.x + .5); vAO = aMat.y; int m = min(vM, ${NM - 1}); vA = uMatA[m]; vB = uMatB[m]; vC = uMatC[m];
  if (uSpin > .5) { float q = uTurnE; vec2 o = vec2(0.);
    if (uSpin < 1.5) { float s = clamp((uEnds.x - p.x) / (uEnds.x - uEnds.y), 0., 1.) * ${NODES - 1}., f = floor(min(s, ${NODES - 2}.)); int i = int(f); q += mix(uTwist[i], uTwist[i + 1], s - f); }
    else if (uSpin > 5.5) q += uDrag.z; else { o = uHandM.yz; q = uHandM.x; if (uSpin > 4.5) q += uDrag.y; else if (uSpin > 3.5) q += uDrag.x; else if (uSpin > 2.5) q += uHandM.w; }
    float s = sin(q), c = cos(q); p.yz -= o; p.yz = vec2(p.y * c - p.z * s, p.z * c + p.y * s) + o; vec2 at = n.yz; n.yz = vec2(n.y * c - n.z * s, n.z * c + n.y * s); if (abs(uSpin - 2.2) < .05) { p.yz = position.yz - at + n.yz; n = vec3(1., 0., 0.); } }
  vP = p; vN = n; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
#if CLIP
  gl_ClipDistance[0] = 1.;
#endif
}`;
const frag = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D;
in vec3 vP, vN, vL; flat in vec4 vA, vB, vC; flat in int vM; in float vAO; out vec4 frag;
${PRINT}uniform vec3 cameraPosition; uniform highp sampler3D uNoise; uniform float uTime, uR, uSpin, uFrom; uniform vec2 uFlash; uniform vec4 uHall; uniform vec4 uLamp; uniform vec4 uCap; uniform vec3 uCapDir;   // uLamp: first x, spacing, y, z
vec3 tone(vec3 c){ c *= 3.; return uGlass > .5 ? print(c) : c; }   // the same print as the engine's; present.js prints when there is a half float picture
const vec3 WARM = vec3(1., .80, .52);
vec4 grit(vec2 u){ return texture(uNoise, vec3(u, .37)); }
// the shaft is a long round bar, so its shadow is a sum in the cross section
float shade(vec3 p, vec2 l){ vec2 a = p.yz, d = l - a; float t = clamp(-dot(a, d) / dot(d, d), 0., 1.); return smoothstep(uR * .80, uR * 1.15, length(a + d * t)); }
// what a mirror sees overhead: the row of lamps, wider the rougher the metal
float row(vec3 p, vec3 r, float w0){ if (r.y < .01) return 0.; float t = (uLamp.z - p.y) / r.y; if (t < 0.) return 0.; vec3 q = p + r * t; float dx = q.x - uLamp.x; dx -= uLamp.y * floor(dx / uLamp.y + .5); float w = .10 + w0 * t; vec2 d = vec2(dx, q.z - uLamp.w) / w; return exp(-dot(d, d)) * .03 / (w * w) * exp(-t * .05); }
// the deckhead is bright round every lamp
float pool(vec3 p, vec3 r){ if (r.y < .02) return 0.; float t = (uLamp.z + .2 - p.y) / r.y; if (t < 0. || t > 60.) return 0.; vec3 q = p + r * t; float dx = q.x - uLamp.x; dx -= uLamp.y * floor(dx / uLamp.y + .5); return .22 / (1. + (dx * dx + (q.z - uLamp.w) * (q.z - uLamp.w)) * 3.) * exp(-t * .05); }
void main(){
  if (vP.x > uFrom) discard;
  vec3 V = cameraPosition - vP; float dist = length(V); V /= dist; vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N; vec3 c = vA.rgb; float r = vA.w, me = vB.x;
  if (vM == 19) { frag = vec4(tone(vec3(5.2, 3.9, 2.3)), 1.); return; }
  vec3 an = abs(vN); vec2 uv = an.y > max(an.x, an.z) ? vL.xz : an.x > an.z ? vL.zy : vL.xy; vec4 t1 = grit(uv * .23), t2 = grit(uv * 1.7 + .3);
  if (vM == 10 && an.y > .7) { vec2 b = abs(fract(vec2(vL.x * 9., vL.z * 30.)) - .5); if (dist < 16. && b.x < .44 && b.y < .33) discard; if (dist >= 16.) c *= .45; }
  bool wat = vM == ${WATER}, line = vM == ${CHALKED};
  if (wat) { vec2 w = grit(vP.xz * .16 + uTime * vec2(.004, .003)).rg + grit(vP.zx * .37 - uTime * vec2(.005, .002)).br - 1.; N = normalize(vec3(w.x * .10, 1., w.y * .10)); c = mix(vec3(.012, .011, .009), vec3(.05, .032, .014), t1.g); r = .04; me = 0.; }
  else if (line) { c = vec3(.46, .45, .43); r = .19; me = 1.; float a = atan(vL.z, vL.y), g = grit(vec2(vL.x * 1.1, a * 1.7)).a, g2 = grit(vec2(vL.x * .07, .3)).g; c *= .80 + .26 * g; c = mix(c, vec3(.17, .11, .055), smoothstep(.55, .85, t1.g) * .45); r += .10 * g; }
  else { c *= .86 + .28 * t1.g; float st = clamp((1. - vAO) * 1.2 + smoothstep(.55, .82, t1.g) * .35 + smoothstep(-1.5, -2.5, vP.y) * .7, 0., 1.) * vC.x * .75; c = mix(c, c * .22 + vec3(.022, .013, .005), st); N = normalize(N + (vec3(t2.r, t2.b, t2.g) - .5) * vB.w); }
  bool fore = vP.x > uHall.w + .004; float dx = vP.x - uLamp.x, k0 = floor(dx / uLamp.y + .5), sh = uSpin > .5 ? 1. : shade(vP + N * .02, uLamp.zw); vec3 irr = vec3(.040, .036, .026) * (fore ? .12 : 1.) * vAO * (.6 + .4 * N.y);
  vec3 col = vec3(0.); float al = r * r + .01;
  for (float k = -1.; k < 1.5; k += 1.) { if (fore && k > -.5) break; vec3 L = (fore ? uHall.xyz : vec3(min(uLamp.x + (k0 + k) * uLamp.y, uLamp.x), uLamp.zw)) - vP; float l2 = dot(L, L) + .05; L *= inversesqrt(l2); irr += WARM * max(dot(N, L), 0.) * sh * 2.6 / l2; }
  if (!fore) irr += WARM * .10 * vAO * max(-N.y * .5 + .7, 0.) * .5;
  float nv = clamp(dot(N, V), .02, 1.), fr = pow(1. - nv, 5.); vec3 F0 = mix(vec3(.04), c, me), F = F0 + (max(vec3(1. - r), F0) - F0) * fr, Rf = reflect(-V, N);
  vec3 seen = WARM * (.010 + .030 * smoothstep(-.2, .5, abs(Rf.z) + Rf.y * .4)) * vAO + (fore ? vec3(0.) : WARM * (row(vP, Rf, r * r * 1.5 + .012) * 9. + pool(vP, Rf)) * sh); if (fore) seen *= .25;
  col = c * (1. - me * .93) * irr * .3183 + seen * F * (wat ? 1.6 : 1.);
  vec3 L = uCap.xyz - vP; float l2 = dot(L, L) + .05; L *= inversesqrt(l2); float cone = smoothstep(.62, .97, dot(-V, uCapDir)) * uCap.w; vec3 H = normalize(L + V); float nh = max(dot(N, H), 0.), q = nh * nh * (al * al - 1.) + 1.;
  col += vec3(1., .93, .80) * cone * max(dot(N, L), 0.) / l2 * (c * (1. - me) * .3183 + F * min(al * al / (3.14 * q * q), 40.) * .30) * .7;
  if (uSpin < .5 && vM == ${MAT.enamel}) col *= mix(.26, 1., uFlash.y);      // an old dial, not a lamp
  if (uFlash.y > 0.) { bool face = uSpin < .5 && vM == ${MAT.enamel}, hand = uSpin > 1.5 && uSpin < 5.5; if (hand) c = mix(vA.rgb, vec3(.60, .58, .50), (1. - smoothstep(.03, .30, uFlash.x)) * uFlash.y * .12); if (face || hand) col = mix(col, c * (vec3(.125, .118, .104) + vec3(.195, .204, .219) * uFlash.x), uFlash.y); }
  frag = vec4(tone(mix(vec3(.030, .024, .014), col, exp(-dist * .016))), 1.);
}`;

export async function makeTunnel(S, R, data, rest = async () => {}) {
  const v = S.v, T = k => v('tunnel.' + k), r = v('shaft.line_diameter') / 2, L = v('shaft.line_length'), xF = -v('shaft_line.flange_to_cyl1') / 1000, xProp = xF - L, xB = xProp + T('bulkhead_to_propeller'), ns = T('sections'), tail = T('tail_length'), Ls = (L - tail) / ns, xEnd = xF - ns * Ls;
  const yw = -T('walkway_below_shaft'), top = T('height_above_shaft'), Rf = r * T('flange_ratio'), tf = 2 * r * T('flange_thickness_ratio'), foot = S.H.oil_pan_bottom, zIn = -(Rf + .22), zOut = zIn - T('walkway_width'), zW = zOut - .45, zE = Rf + .75, zc = (zIn + zOut) / 2;
  const group = new THREE.Group(); group.matrixAutoUpdate = false;
  const dial = { y: r + .68, z: .02, x: xB - 3.3, R: .62 }, lampGap = Ls / T('lamps_per_section'), lamp = new THREE.Vector4(xB - 1.6, -lampGap, top - .20, zc + .25); lamp.y = Math.abs(lampGap);
  const own = { uTurnE: { value: 0 }, uTwist: { value: new Float32Array(NODES) }, uEnds: { value: new THREE.Vector2(xF, xProp) }, uHandM: { value: new THREE.Vector4(0, dial.y, dial.z, 0) }, uMatA: { value: matA }, uMatB: { value: matB }, uMatC: { value: matC }, uDrag: { value: new THREE.Vector3() }, uHall: { value: new THREE.Vector4(xB + .30, yw + 2.62, zc, xB) }, uFlash: { value: new THREE.Vector2() }, uR: { value: r }, uLamp: { value: lamp }, uNoise: R.U.uNoise, uTime: R.U.uTime, uExposure: R.U.uExposure, uGlass: R.U.uGlass, uLut: R.U.uLut, uCap: R.U.uCap, uCapDir: R.U.uCapDir };
  const clip = !!R.gl.getContext().getExtension('WEBGL_clip_cull_distance');
  const add = (m, spin, xs, from = 99) => { const g = new THREE.InstancedBufferGeometry(), n = m.m.length, am = new Float32Array(n * 2); for (let i = 0; i < n; i++) { am[i * 2] = m.m[i]; am[i * 2 + 1] = m.l[i * 3]; }
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(m.p), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(m.n), 3)); g.setAttribute('aMat', new THREE.BufferAttribute(am, 2)); g.setAttribute('iX', new THREE.InstancedBufferAttribute(new Float32Array(xs), 1)); g.setIndex(m.i); g.instanceCount = xs.length;
    const q = new THREE.Mesh(g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: vert, fragmentShader: frag, defines: { CLIP: clip ? 1 : 0 }, side: THREE.DoubleSide, uniforms: { ...own, uSpin: { value: spin }, uFrom: { value: from } } })); q.frustumCulled = false; q.matrixAutoUpdate = false; group.add(q); return q; };
  const face = (g, x, y, z, q, m, nx = 1, seg = 40, a0 = 0, a1 = 6.28319, l = [1, 1, 1]) => { const c = g.v([x, y, z], [nx, 0, 0], m, l); let p = 0; for (let k = 0; k <= seg; k++) { const a = a0 + (a1 - a0) * k / seg, i = g.v([x, y + Math.cos(a) * q, z + Math.sin(a) * q], [nx, 0, 0], m, l); if (k) g.i.push(c, p, i); p = i; } };
  const arc = (g, xa, xb, q, m, a0 = 0, a1 = 6.28319, seg = 40, y = 0, z = 0, l = [1, 1, 1]) => { let p = 0; for (let k = 0; k <= seg; k++) { const a = a0 + (a1 - a0) * k / seg, c = Math.cos(a), s = Math.sin(a), i = g.v([xa, y + c * q, z + s * q], [0, c, s], m, l); g.v([xb, y + c * q, z + s * q], [0, c, s], m, l); if (k) g.i.push(p, i, i + 1, p, i + 1, p + 1); p = i; } };
  const nut = (g, x, nx, y, z, q, m = MAT.turned) => { const h = q * .85; face(g, x + nx * .0015, y, z, q * 1.75, MAT.castskin, nx, 14, 0, 6.28319, [.12, 1, 1]); arc(g, Math.min(x, x + nx * .008), Math.max(x, x + nx * .008), q * 1.30, m, 0, 6.28319, 12, y, z); face(g, x + nx * .008, y, z, q * 1.30, m, nx, 12, 0, 6.28319, [.55, 1, 1]);
    const at = (a, d) => [x + nx * d, y + Math.cos(a) * q * 1.12, z + Math.sin(a) * q * 1.12]; for (let k = 0; k < 6; k++) { const a = k / 6 * 6.28319, b = (k + 1) / 6 * 6.28319, c = (a + b) / 2, n = [0, Math.cos(c), Math.sin(c)], i = [at(a, .008), at(b, .008), at(b, h), at(a, h)].map(p => g.v(p, n, m, [.8, 1, 1])); g.i.push(i[0], i[1], i[2], i[0], i[2], i[3]); }
    face(g, x + nx * h, y, z, q * 1.12, m, nx, 6); arc(g, Math.min(x + nx * h, x + nx * (h + q * .5)), Math.max(x + nx * h, x + nx * (h + q * .5)), q * .62, MAT.castskin, 0, 6.28319, 10, y, z); face(g, x + nx * (h + q * .5), y, z, q * .62, MAT.castskin, nx, 10); };
  const starts = Array.from({ length: ns }, (_, i) => xF - i * Ls);
  // one forged length with a flange at each end; the studs go round with it
  { const g = new Mesh(), xs = [0, -tf, -tf - .10, -Ls * .25, -Ls * .5, -Ls * .75, -Ls + tf + .10, -Ls + tf, -Ls], rr = [Rf, Rf, r, r, r, r, r, Rf, Rf], seg = 40;
    for (let k = 0; k + 1 < xs.length; k++) { const s0 = g.m.length; for (let j = 0; j <= seg; j++) { const a = j / seg * 6.28319, c = Math.cos(a), s = Math.sin(a), sl = (rr[k + 1] - rr[k]) / (xs[k] - xs[k + 1]), q = Math.hypot(1, sl); for (const i of [k, k + 1]) g.v([xs[i], rr[i] * c, rr[i] * s], [sl / q, c / q, s / q], CHALKED, [1, 1, 1]); } for (let j = 0; j < seg; j++) { const a = s0 + j * 2; g.i.push(a, a + 2, a + 3, a, a + 3, a + 1); } }
    const nb = T('coupling_bolts'), rb = (Rf + r) / 2 + .02; for (let k = 0; k < nb; k++) { const a = (k + .5) / nb * 6.28319, y = Math.cos(a) * rb, z = Math.sin(a) * rb, b = r * .13; nut(g, -tf, -1, y, z, b); nut(g, -Ls + tf, 1, y, z, b); }
    add(g, 1, starts); } await rest();
  // what stands still, once for every length: bearing on its pedestal, frames, rail, tray, lamps
  { const g = new Mesh(), xb = -Ls * .82, hb = r * 1.55, wb = r * 1.7, G = MAT.green, C = MAT.cream;
    for (const [w, q] of [[wb, hb], [wb * .55, hb * 1.12]]) { arc(g, xb - w, xb + w, q, G, -Math.PI / 2, Math.PI / 2, 24); for (const e of [-1, 1]) face(g, xb + e * w, 0, 0, q, G, e, 24, -Math.PI / 2, Math.PI / 2, [.85, 1, 1]); }
    g.box(xb - wb, xb + wb, -hb, 0, -hb, hb, G, [.85, 1, 1]); g.box(xb - wb * 1.25, xb + wb * 1.25, -hb - .06, -hb, -hb * 1.35, hb * 1.35, G, [.8, 1, 1]);
    for (const e of [-1, 1]) for (const s of [-1, 1]) g.tube([[xb + e * wb * .8, -hb, s * hb * 1.2], [xb + e * wb * .8, -hb + .11, s * hb * 1.2]], .04, MAT.turned, 6);
    for (const e of [-1, 0, 1]) g.box(xb + e * wb - .02, xb + e * wb + .02, foot, -hb - .06, -hb * 1.3, hb * 1.3, C, [.7, 1, 1]); g.box(xb - wb * 1.25, xb + wb * 1.25, foot, -hb - .06, -.02, .02, C, [.6, 1, 1]);
    for (const e of [-.5, .5]) { const eye = []; for (let k = 0; k <= 12; k++) { const a = k / 12 * 6.28319; eye.push([xb + e * wb + Math.sin(a) * .055, hb + .075 - Math.cos(a) * .055, 0]); } g.tube(eye, .016, MAT.turned, 6); }
    const nf = 4; for (let k = 0; k < nf; k++) { const x = -Ls * (k + .5) / nf; for (const [a, b] of [[zW, zW + .16], [zE - .16, zE]]) g.box(x - .012, x + .012, foot, top, a, b, C, [.8, 1, 1]); g.box(x - .012, x + .012, top - .18, top, zW, zE, C, [.75, 1, 1]); g.box(x - .012, x + .012, foot, foot + .42, zW, zE, MAT.plate, [.6, 1, 1]); }
    const np = 7; for (let k = 0; k < np; k++) { const x = -Ls * (k + .5) / np; g.tube([[x, yw, zIn], [x, yw + 1.05, zIn]], .020, MAT.yellow, 6); g.box(x - .03, x + .03, foot, yw - .04, zOut + .02, zOut + .08, MAT.plate, [.6, 1, 1]); }
    for (let k = 0; k < 24; k++) { const x = -Ls * (k + .5) / 24; g.box(x - .015, x + .015, top - .52, top - .505, zW + .02, zW + .38, MAT.turned, [.9, 1, 1]); }
    for (let k = 0; k < T('lamps_per_section'); k++) { const x = -((xF - lamp.x) % lampGap) - k * lampGap, y = lamp.z, z = lamp.w; g.box(x - .17, x + .17, y + .06, top, z - .07, z + .07, MAT.castskin); g.ball([x, y + .02, z], .085, MAT.bulb, [1, 1, 1], .8); for (const e of [-.09, 0, .09]) g.tube([[x + e, y + .06, z - .11], [x + e, y - .07, z - .06], [x + e, y - .07, z + .06], [x + e, y + .06, z + .11]], .006, MAT.turned, 4); }
    add(g, 0, starts, xB - .02); } await rest();
  // the long plates, both bulkheads, the door, the gland
  { const g = new Mesh(), n = 28, C = MAT.cream, one = [1, 1, 1], ro_ = Rf * 1.42 + .1, hall_ = own.uHall.value.toArray(), strip = (a, b, m, l) => { for (let k = 0; k < n; k++) { const x0 = xB + (xEnd - xB) * k / n, x1 = xB + (xEnd - xB) * (k + 1) / n; g.quad([x1, ...a], [x0, ...a], [x0, ...b], [x1, ...b], m, l); } };
    strip([foot, zW], [top, zW], C, one); strip([top, zE], [foot, zE], C, one); strip([top, zW], [top, zE], C, one); strip([foot + .20, zE], [foot + .20, zW], WATER, one);
    strip([yw, zIn], [yw, zOut], MAT.grating, one); strip([yw - .06, zIn], [yw, zIn], MAT.plate, one);
    for (const [y, q] of [[1.05, .024], [.55, .018]]) g.tube([[xEnd, yw + y, zIn], [xB - .9, yw + y, zIn]], q, MAT.yellow, 8); g.tube([[xEnd, yw + .06, zIn], [xB - .9, yw + .06, zIn]], .012, MAT.yellow, 4);
    for (const z of [zW + .02, zW + .38]) g.box(xEnd, xB, top - .56, top - .48, z - .006, z + .006, MAT.turned); for (let k = 0; k < 7; k++) g.tube([[xEnd, top - .475 + (k % 2) * .012, zW + .07 + k * .043], [xB - .1, top - .475 + (k % 2) * .012, zW + .07 + k * .043]], .017 + (k % 3) * .003, MAT.rubber, 6);
    g.tube([[xEnd, foot + .62, zE - .25], [xB, foot + .62, zE - .25]], .075, MAT.redlead, 10); g.tube([[xEnd, .95, zE - .16], [xB, .95, zE - .16]], .05, MAT.green, 8);
    // forward bulkhead with a round hole for the gland and an open door on the port side
    const dz0 = zc - .42, dz1 = zc + .42, dy0 = yw + .22, dy1 = yw + 2.02, wall = (y0, y1, z0, z1) => g.box(xB - .008, xB + .008, y0, y1, z0, z1, C); wall(foot, 16, -12.6, zW); wall(top, 16, zW, zE); wall(foot, 16, zE, 9.8); for (let z = -12.2; z < 9.8; z += .8) if (z < dz0 - .15 || z > ro_) g.box(xB + .008, xB + .15, foot, 16, z - .006, z + .006, C, [.75, 1, 1]); for (const y of [4.6, 8.2, 12]) g.box(xB + .008, xB + .28, y - .012, y, -12.6, 9.8, C, [.75, 1, 1]); wall(foot, top, zW, dz0); wall(foot, dy0, dz0, dz1); wall(dy1, top, dz0, dz1); wall(foot, top, dz1, -Rf); wall(Rf, top, -Rf, Rf); wall(foot, -Rf, -Rf, Rf); wall(foot, top, Rf, zE); { const y = hall_[1], z = hall_[2], x = hall_[0]; g.box(xB + .008, x - .05, y + .02, y + .10, z - .05, z + .05, MAT.castskin); g.ball([x, y, z], .085, MAT.bulb, one, .8); }
    const seg = 32, ro = Rf * 1.42; for (const e of [-1, 1]) for (let k = 0; k < seg; k++) { const a = k / seg * 6.28319, b = (k + 1) / seg * 6.28319, x = xB + e * .05, at = (q, w) => [x, Math.cos(q) * w, Math.sin(q) * w]; g.quad(at(a, r + .02), at(b, r + .02), at(b, ro), at(a, ro), MAT.green, [.9, 1, 1]); g.quad([xB, Math.cos(a) * ro, Math.sin(a) * ro], [xB, Math.cos(b) * ro, Math.sin(b) * ro], at(b, ro), at(a, ro), MAT.green); }
    for (let k = 0; k < 16; k++) { const a = k / 16 * 6.28319, y = Math.cos(a) * ro * .9, z = Math.sin(a) * ro * .9; nut(g, xB + .05, 1, y, z, .024); nut(g, xB - .05, -1, y, z, .024); }
    for (const [a, b, c, d] of [[dy0 - .07, dy0, dz0 - .07, dz1 + .07], [dy1, dy1 + .07, dz0 - .07, dz1 + .07], [dy0, dy1, dz0 - .07, dz0], [dy0, dy1, dz1, dz1 + .07]]) g.box(xB - .06, xB + .06, a, b, c, d, MAT.yellow); g.box(xB - .13, xB - .07, dy0 - .05, dy1 + .05, dz0 - .95, dz0 - .08, MAT.green);
    // aft bulkhead: the shaft goes into the stern tube
    g.box(xEnd - .02, xEnd, foot, top, zW, zE, C); g.tube([[xEnd, 0, 0], [xEnd + .5, 0, 0]], Rf * 1.15, MAT.green, 28);
    // the repeater: a round case over the shaft, facing whoever comes through the door
    const { x, y, z, R: q } = dial, ring = (w, h0, h1, m) => { for (let k = 0; k < 48; k++) { const a = k / 48 * 6.28319, b = (k + 1) / 48 * 6.28319, P = (a, d, X) => [X, y + Math.cos(a) * d, z + Math.sin(a) * d]; g.quad(P(a, w, h1), P(b, w, h1), P(b, w, h0), P(a, w, h0), m); g.quad(P(a, w - .035, h1), P(b, w - .035, h1), P(b, w, h1), P(a, w, h1), m); } }; ring(q + .05, x - .10, x + .035, MAT.brass);
    face(g, x, y, z, q * 1.04, MAT.enamel, 1, 48);
    g.tube([[x - .06, y + q, z], [x - .06, top, z]], .025, MAT.green, 8); g.tube([[x - .06, y + q + .05, z - .10], [x + .16, y + q + .13, z - .10], [x + .30, y + q + .10, z - .10]], .010, MAT.turned, 6); g.tube([[x + .34, y + q + .12, z - .10], [x + .27, y + q + .05, z - .10]], [.030, .055], MAT.rubber, 12);
    add(g, 0, [0]); } await rest();
  // One line painted over the door, both sides. EMMA2013 pp. 15 to 17: the door was closed and worked, 24 minutes after the first alarm the cable seals in the same bulkhead burst.
  { const c = document.createElement('canvas'); c.width = 1024; c.height = 128; const k = c.getContext('2d'); k.fillStyle = '#000'; k.fillRect(0, 0, 1024, 128); k.fillStyle = '#fff'; k.textAlign = 'center'; k.textBaseline = 'middle'; k.font = '46px plate, "DIN Alternate", sans-serif'; k.fillText('SUEZ, 1 FEBRUARY 2013', 512, 34, 1000); k.fillText('THE DOOR HELD. THE CABLE SEALS DID NOT.', 512, 92, 1000);
    const t = new THREE.CanvasTexture(c), g = new THREE.BufferGeometry(), P = [], uv = [], y0 = yw + 2.13, y1 = y0 + .125, h = .5; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4;
    for (const e of [1, -1]) { const x = xB + e * .0095, a = zc + e * h, b = zc - e * h; for (const [y, z, u, w] of [[y0, a, 0, 0], [y0, b, 1, 0], [y1, b, 1, 1], [y0, a, 0, 0], [y1, b, 1, 1], [y1, a, 0, 1]]) { P.push(x, y, z); uv.push(u, w); } }
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(uv), 2));
    const q = new THREE.Mesh(g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uT: { value: t }, uLut: R.U.uLut, uExposure: R.U.uExposure, uGlass: R.U.uGlass }, vertexShader: 'precision highp float; in vec3 position; in vec2 uv; uniform mat4 viewMatrix, projectionMatrix; out vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: `precision highp float; precision highp sampler3D;\n${PRINT}in vec2 vU; uniform sampler2D uT; out vec4 frag; void main(){ float a = texture(uT, vU).r; if (a < .02) discard; vec3 c = vec3(.030, .010, .008); frag = vec4(uGlass > .5 ? print(c) : c, a * .92); }` })); q.frustumCulled = false; q.matrixAutoUpdate = false; q.renderOrder = 1; group.add(q); }
  await rest();
  // two hands at true angle. Black goes with the engine flange and carries a scale of single degrees; red goes with the propeller, 121 m aft.
  const X = dial.x, D = dial.R, one = [1, 1, 1], at = (x, q, e, a = 0) => { const c = Math.cos(a), t = Math.sin(a); return [x, dial.y + c * q - t * e, dial.z + t * q + c * e]; }, bar = (g, x, m, q0, w0, q1, w1, a = 0) => g.quad(at(x, q0, -w0, a), at(x, q0, w0, a), at(x, q1, w1, a), at(x, q1, -w1, a), m, one);
  // the engine: a slim arrow. The scale turns with it, whole degrees to the lagging side, and one numeral says what they are.
  { const g = new Mesh(), m = MAT.rubber; bar(g, X + .012, m, -.13 * D / .42, .010, D * .54, .005); bar(g, X + .012, m, D * .50, .030, D * .70, .0006); face(g, X + .014, dial.y, dial.z, .034, m, 1, 24);
    for (let d = -40; d <= 80; d++) { const ten = d % 10 === 0, five = d % 5 === 0; bar(g, X + .004, m, D * (ten ? .84 : five ? .87 : .91), ten ? .0056 : five ? .0036 : .0021, D * .985, ten ? .0056 : five ? .0036 : .0021, -d * RAD); }
    // figures from strokes: [e0, q0, e1, q1] in a box one wide and two high, plus e is the reader's left
    const T_ = .13, F = { 0: [[0, 0, 1, T_ * 2], [0, 2 - T_ * 2, 1, 2], [0, 0, T_ * 2, 2], [1 - T_ * 2, 0, 1, 2]], 1: [[.37, 0, .63, 2]], 2: [[0, 0, 1, .26], [0, .87, 1, 1.13], [0, 1.74, 1, 2], [0, 1, .26, 2], [.74, 0, 1, 1]], 3: [[0, 0, 1, .26], [.0, .87, .8, 1.13], [0, 1.74, 1, 2], [0, 0, .26, 2]], 4: [[0, 0, .26, 2], [0, .75, 1, 1.01], [.74, .75, 1, 2]], 5: [[0, 0, 1, .26], [0, .87, 1, 1.13], [0, 1.74, 1, 2], [0, 0, .26, 1], [.74, 1, 1, 2]], 6: [[0, 0, 1, .26], [0, .87, 1, 1.13], [0, 1.74, 1, 2], [0, 0, .26, 1], [.74, 0, 1, 2]], 7: [[0, 1.74, 1, 2], [0, 0, .26, 2]] };
    const w = .028, gap = .010, h = new Mesh(); for (const d of [0, 10, 20, 30, 40, 50, 60, 70]) { const t = String(d), W = t.length * w + (t.length - 1) * gap, qc = D * .82 - w * 1.25, n = [1, Math.cos(-d * RAD) * qc, Math.sin(-d * RAD) * qc]; [...t].forEach((c, i) => { const e0 = W / 2 - (i + 1) * w - i * gap; for (const [a0, b0, a1, b1] of F[c]) { const q = [[a0, b0], [a1, b0], [a1, b1], [a0, b1]].map(([a, b]) => h.v([X + .004, dial.y + n[1] + (b - 1) * w, dial.z + n[2] + e0 + a * w], n, m, one)); h.i.push(q[0], q[1], q[2], q[0], q[2], q[3]); } }); }
    add(h, 2.2, [0]);   // they hang upright from their places on the scale, however far it has turned
    add(g, 2, [0]); }
  // the propeller, 121 m aft: its own four blades on a stalk
  { const g = new Mesh(), m = MAT.yellow, qc = D * .50, x = X + .020; bar(g, x, m, -.09, .008, D * .83, .0030); face(g, x + .002, dial.y, dial.z, .024, m, 1, 24); { const [, y, z] = at(x, qc, 0); face(g, x + .006, y, z, .016, m, 1, 16); for (let b = 0; b < 4; b++) { const a = (b + .5) / 4 * 6.28319, c = Math.cos(a), t = Math.sin(a), pts = []; for (let k = 0; k <= 12; k++) { const u = k / 12 * 6.28319, q = .044 + Math.cos(u) * .034, e = Math.sin(u) * .0195 + (q - .044) * .28; pts.push([y + c * q - t * e, z + t * q + c * e]); } const o = g.v([x + .004, y + c * .044, z + t * .044], [1, 0, 0], m, one); let p = 0; pts.forEach(([yy, zz], k) => { const i = g.v([x + .004, yy, zz], [1, 0, 0], m, one); if (k) g.i.push(o, p, i); p = i; }); } } add(g, 3, [0]); }
  for (const n of [4, 5]) { const g = new Mesh(), e = n === 4 ? -1 : 1, y = dial.y + dial.R * .985, h = dial.R * .05; const a = [X + .007, y, dial.z], b = [X + .007, y + h, dial.z], c = [X + .007, y + h * .5, dial.z + e * .034]; g.quad(a, b, c, c, MAT.redlead, [1, 1, 1]); g.box(X + .005, X + .009, y - .012, y + h, dial.z - .003, dial.z + .003, MAT.redlead, [1, 1, 1]); add(g, n, [0]); }
  await rest();
  // Beside the flywheel a loose heavy ring that turns evenly, as in a Geiger torsiograph. One chalk line runs across rim and ring: while the shaft runs evenly it stays one line.
  { const tu = R.groups.turn?.mesh.material.uniforms, q = tu ? tu.uSize.value.y / 2 : v('flywheel.radius') / 1000, aft = tu ? tu.uLo.value.x : xF, w = T('even_ring_width'), hub = xF - tf - .16 - w / 2, x1 = aft - .04, x0 = hub - w / 2, sp = q * .86, g = new Mesh();
    arc(g, x0, x1, q, MAT.castskin, 0, 6.28319, 72); arc(g, x0, x1, sp, MAT.castskin, 0, 6.28319, 72); for (const [x, nx] of [[x0, -1], [x1, 1]]) { let p = 0; for (let k = 0; k <= 72; k++) { const a = k / 72 * 6.28319, c = Math.cos(a), t = Math.sin(a), i = g.v([x, c * sp, t * sp], [nx, 0, 0], MAT.castskin); g.v([x, c * q, t * q], [nx, 0, 0], MAT.castskin); if (k) g.i.push(p, i, i + 1, p, i + 1, p + 1); p = i; } }
    for (let k = 0; k < 6; k++) { const a = (k + .5) / 6 * 6.28319, c = Math.cos(a), t = Math.sin(a); g.tube([[hub, c * r * 1.25, t * r * 1.25], [hub, c * sp, t * sp]], .045, MAT.turned, 8); } arc(g, hub - w / 2, hub + w / 2, r * 1.28, MAT.bronze, 0, 6.28319, 32); for (const e of [-1, 1]) face(g, hub + e * w / 2, 0, 0, r * 1.28, MAT.bronze, e, 32);
    const h = .012, chalk = (g, xa, xb) => arc(g, xa, xb, q + .003, MAT.enamel, -h / q * 1.6, h / q * 1.6, 2), side = (g, x) => g.quad([x, sp, -h], [x, sp, h], [x, q, h], [x, q, -h], MAT.enamel, [1, 1, 1]); chalk(g, x0, x1); side(g, x0 - .003); add(g, 6, [0]);
    const f = new Mesh(); chalk(f, aft, aft + .20); side(f, aft - .003); add(f, 1, [0]); }
  R.scene.add(group);

  // Angle of nine points of the line against the flywheel: steady wind-up under the brake torque plus every order, all from shake.js (twist), which agrees with analysis/torsion.json page_twist.
  // S.th hurries and lags with the crank (state.js); the ring beside the flywheel is drawn back by the flywheel's own swing, so it turns evenly.
  let last = null, was = null, mix = 1; const line = new Float64Array(NODES + 1), tmp = new Float64Array(NODES + 1), far = [];
  const angles = (m, th, out) => { const t = m?.twist; if (!t) return out.fill(0); const f = t.masses.indexOf('flywheel'), at = i => t.harmonics[i].reduce((q, h) => q + h.amp * Math.cos(h.order * th + h.phase), 0), own0 = at(f); for (let i = 0; i < NODES; i++) out[i] = i ? t.mean_deg[f + i] - t.mean_deg[f] + at(f + i) - own0 : 0; out[NODES] = -own0; return out; };
  const LATE = 12, calm = matchMedia('(prefers-reduced-motion: reduce)').matches, hands = own.uHandM.value, flash = own.uFlash.value, shot = new Float64Array(NODES + 1); let next = null, since = 9, on = 0;
  const strobe = (dt, th, even, m) => { on += ((S.slow > .5 ? 1 : 0) - on) * Math.min(1, dt * 3); if (on < .02) { on = 0; next = null; hands.x = th * RAD; hands.w = line[NODES - 1] * RAD; flash.set(1, 0); return; }
    if (next === null || Math.abs(next - th) > 720) next = Math.ceil(th / 360) * 360; since += dt; if (th >= next) { angles(m, even - (th - next) * RAD, shot); if (was && mix < .999) { angles(was, even - (th - next) * RAD, tmp); for (let i = 0; i <= NODES; i++) shot[i] = tmp[i] * (1 - mix) + shot[i] * mix; } hands.x = next * RAD; hands.w = shot[NODES - 1] * RAD; since = 0; next += 360 + LATE; if (next >= 360000) next -= 360000; }
    flash.set(calm ? 1 : Math.exp(-since / .16), on); };   // the flash itself is far shorter; the eye holds what it saw about this long
  const TUN = { room: true, group, dial, x: { flange: xF, bulkhead: xB, end: xEnd, propeller: xProp }, twist: 0,
    // f 0: at bay 1 on the crank storey; 1: through the door, on the walkway
    pose(f, tall) { const p = [xB - (tall ? .35 : .55), yw + 1.72, zIn - (tall ? .25 : .34)], fov = tall ? 78 : 58, half = Math.atan(Math.tan(fov * RAD / 2) * innerWidth / innerHeight), rim = Math.atan((dial.z + dial.R + .06 - p[2]) / (p[0] - dial.x)), far = 9;
      return { position: p, target: [p[0] - far, .12, p[2] + far * Math.tan(Math.max(Math.atan((-.20 - p[2]) / far), rim + .045 - half))], fov }; },   // however narrow the glass, the whole dial is in it
    update(dt, V) { if (S.modes !== last) { was = last; last = S.modes; mix = was ? 0 : 1; } mix += (1 - mix) * (1 - Math.exp(-dt / 2.2)); const a = S.th * RAD, even = a - (S.heave ? S.heave[0] * Math.sin(a) + S.heave[1] * Math.cos(a) : 0); angles(last, even, line); if (was && mix < .999) { angles(was, even, tmp); for (let i = 0; i <= NODES; i++) line[i] = tmp[i] * (1 - mix) + line[i] * mix; }
      own.uTurnE.value = a; for (let i = 0; i < NODES; i++) own.uTwist.value[i] = line[i] * RAD; TUN.twist = -line[NODES - 1]; TUN.flywheel = -line[NODES];
      // the drag hands remember the last three turns, however slow time runs
      const q = line[NODES - 1]; if (far.length && S.th < far.at(-1)[0]) far.length = 0; if (!far.length || S.th - far.at(-1)[0] > 3) far.push([S.th, q]); while (far.length > 1 && S.th - far[0][0] > 1080) far.shift(); let lo = q, hi = q; for (const e of far) { lo = Math.min(lo, e[1]); hi = Math.max(hi, e[1]); } own.uDrag.value.set(hi * RAD, lo * RAD, line[NODES] * RAD); TUN.reach = [-hi, -lo]; strobe(dt, S.th, even, last); if (R.cam.position.x < xB + 1) R.drops.visible = false;
      group.visible = !(V?.c < .9) && R.cam.position.x < S.X[1] && R.cam.position.y < 3; } };
  return TUN;
}
