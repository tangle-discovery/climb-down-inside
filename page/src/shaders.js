// One surface shader for every solid in the engine, one for the room, one volume shader for the gas, one for drops and glows.
// The light is that of page/still/render.py: four cold softboxes and a night sky worked out at every point, everything that bounces read from a small grid baked in Cycles, and the still's own print at the end.
export const MAXBAY = 16, NMAT = 34, NPAN = 5;
const head = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; precision highp sampler2DArray;
`;
// scene light to screen: AgX, medium high contrast, exactly as Blender prints the still (page/still/light/lut.py)
export const PRINT = /* glsl */`
uniform highp sampler3D uLut; uniform float uExposure, uGlass, uLift;       // uGlass 1: straight to the screen, 0: scene light for present.js to print. uLift: the shadows and the middle opened for a phone held in daylight, the lamps left alone
vec3 print(vec3 c){ vec3 s = clamp((log2(max(c * uExposure, vec3(1e-6)) / .18) + 10.) / 16.5, 0., 1.); vec3 o = texture(uLut, s * (31. / 32.) + .5 / 32.).rgb; return o * (1. + uLift * pow(1. - dot(o, vec3(.30, .59, .11)), 6.)); }
`;
const light = /* glsl */`
uniform sampler3D uNoise; uniform sampler2DArray uEnv; uniform sampler2D uShade, uGrid;
uniform vec4 uPan[${NPAN * 4}]; uniform vec3 uPanL[${NPAN}];
uniform vec3 uVolLo, uVolHi, uVolN; 
#define OPEN
uniform float uOpen, uShut; uniform mat4 uShadeM; uniform vec4 uShadeK; uniform vec2 uShadeN;      // K: 1/size of the shadow picture, spread, 1 softboxes or 2 caged lamp; N: near, far
uniform vec4 uProbe[8]; uniform vec3 uBoxLo, uBoxHi; uniform float uBayAt;
const float PI = 3.14159265;
float S(float x){ return x / sqrt(1. + x * x); }
float box(float x, float s){ float k = .9 / max(s, .004); return .5 * (S((x + 1.) * k) - S((x - 1.) * k)); }
vec3 grid(vec2 q, float z, float f){ vec2 k = 1. / vec2(uVolN.x * uVolN.z, uVolN.y * 6.); float z0 = min(floor(z), uVolN.z - 2.); vec2 u = vec2(z0 * uVolN.x + q.x, f * uVolN.y + q.y) * k; return mix(textureLod(uGrid, u, 0.).rgb, textureLod(uGrid, u + vec2(uVolN.x * k.x, 0.), 0.).rgb, z - z0); }
vec3 vol(vec3 p, vec3 n){                    // light from everywhere but the four softboxes' first throw: six directions a point, composed once a frame by gridFrag
  vec3 q = clamp((p - uVolLo) / (uVolHi - uVolLo), 0., 1.) * (uVolN - 1.), w = n * n; vec2 xy = q.xy + .5;
  return grid(xy, q.z, n.x < 0. ? 1. : 0.) * w.x + grid(xy, q.z, n.y < 0. ? 3. : 2.) * w.y + grid(xy, q.z, n.z < 0. ? 5. : 4.) * w.z; }
vec3 envAt(vec3 d, float lod, float k){ d = normalize(d); return textureLod(uEnv, vec3(.5 + atan(d.x, -d.z) / 6.2831853, .5 + asin(clamp(d.y, -1., 1.)) / PI, k), lod).rgb; }
vec3 env(vec3 P, vec3 R, float r){           // what a polished face there mirrors, moved to the place it is seen from
  if (uShut > .5) { vec3 p = P - vec3(uBayAt, 0., 0.), lo = vec3(-.9, -2.4, -2.1), hi = vec3(.9, 4.8, 2.1); p.x = mod(p.x + .84, 1.68) - .84; vec3 t = (mix(lo, hi, step(0., R)) - p) / (R + step(abs(R), vec3(1e-4)) * 1e-4); return envAt(p + R * max(min(min(t.x, t.y), t.z), .05) - uProbe[4].xyz, clamp(r * 7.5, 0., 6.), 4.); }
  vec3 t = (mix(uBoxLo, uBoxHi, step(0., R)) - P) / (R + step(abs(R), vec3(1e-4)) * 1e-4), h = P + R * min(min(t.x, t.y), t.z); float lod = clamp(r * 7.5, 0., 6.); 
  float x = clamp((P.x - uProbe[0].x) / max(uProbe[1].x - uProbe[0].x, .1), 0., 2.), i = min(floor(x), 1.), f = x - i; int j = int(i); return mix(envAt(h - uProbe[j].xyz, lod, i), envAt(h - uProbe[j + 1].xyz, lod, i + 1.), f); }
float seen(vec2 u, float z, float persp){ float d = textureLod(uShade, u, 0.).r; return persp > .5 ? uShadeN.x * uShadeN.y / (uShadeN.y - d * (uShadeN.y - uShadeN.x)) : d; }
float shade(vec3 P, vec3 N, vec2 px){        // the soft edge of one shadow: of the softboxes' straight rays, or of the caged lamp from one point
  float persp = uShadeK.w - 1.; vec4 q = uShadeM * vec4(P + N * (persp > .5 ? .012 : .035), 1.); if (persp > .5 && q.w < .05) return 1.; vec2 s = q.xy / q.w * .5 + .5; if (s.x < 0. || s.y < 0. || s.x > 1. || s.y > 1.) return 1.; float z = persp > .5 ? q.w - .012 : q.z * .5 + .5 - .0008;
  float a = fract(52.9829189 * fract(dot(px, vec2(.06711056, .00583715)))) * 6.2832, o = 0., gap = 0., n = 0.; mat2 m = mat2(cos(a), -sin(a), sin(a), cos(a));
#if RICH
  for (int i = 0; i < 6; i++) { float r = sqrt((float(i) + .5) / 6.), b = float(i) * 2.39996, d = seen(s + m * vec2(cos(b), sin(b)) * r * uShadeK.xy * 20., z, persp); if (d < z) { gap += persp > .5 ? (z - d) / d : z - d; n += 1.; } } if (n < .5) return 1.;
  float w = clamp(gap / n * uShadeK.z / (persp > .5 ? z : 1.), 1.3, 30.);
  for (int i = 0; i < 14; i++) { float r = sqrt((float(i) + .5) / 14.), b = float(i) * 2.39996; o += step(z, seen(s + m * vec2(cos(b), sin(b)) * r * uShadeK.xy * w, z, persp)); } return o / 14.;
#else
  for (int i = 0; i < 4; i++) { float b = float(i) * 1.5708; o += step(z, seen(s + m * vec2(cos(b), sin(b)) * uShadeK.xy * 2.5, z, persp)); } return o * .25;
#endif
}
// the softboxes: light thrown on a face, and their blurred square mirrored in it at two roughnesses (the steel and the oil on it)
void panels(vec3 P, vec3 N, vec3 R, vec3 Rc, float s, float sc, float sh, out vec3 M, out vec3 sp, out vec3 co){
  M = sp = co = vec3(0.); if (uOpen < .01) return;
  for (int i = 0; i < ${NPAN}; i++) { vec4 c = uPan[i * 4]; vec3 l = c.xyz - P, U = uPan[i * 4 + 1].xyz, W = uPan[i * 4 + 2].xyz, n = uPan[i * 4 + 3].xyz; float d2 = dot(l, l), d = sqrt(d2), cl = max(-dot(l, n) / d, 0.), hs = c.w, o = i < 4 ? sh : .3 + .7 * sh; if (cl <= 0.) continue;
    if (i < 4) M += uPanL[i] * (4. * hs * hs * cl * max(dot(N, l) / d, 0.) / (PI * d2) * o);
    float q = dot(R, l); if (q > 0.) { vec3 h = R * (d2 / q) - l; sp += uPanL[i] * (box(dot(h, U) / hs, s * d / hs) * box(dot(h, W) / (hs * cl), s * d / (hs * cl)) * o); }
    q = dot(Rc, l); if (q > 0.) { vec3 h = Rc * (d2 / q) - l; co += uPanL[i] * (box(dot(h, U) / hs, sc * d / hs) * box(dot(h, W) / (hs * cl), sc * d / (hs * cl)) * o); } }
  M *= uOpen; sp *= uOpen; co *= uOpen; }
float lobe(vec3 R, vec3 D, float s, float rad){ s = s * s + rad * rad; float t = 2. * (1. - dot(R, D)); return (.8 * exp(-t / (2. * s)) + .2 / ((1. + t / (2. * s) * .5) * (1. + t / (2. * s) * .5))) / (2. * PI * s); }
`;
// the fires: a lamp in the open bore and the broad flood that comes down past the running gear, summed over all bays
const fires = /* glsl */`
#ifndef OPEN
#define OPEN
uniform float uOpen;
#endif
uniform vec4 uGasC[${MAXBAY}], uGas[${MAXBAY}], uBay[${MAXBAY}], uGlow[${MAXBAY}]; uniform float uTopDrop, uJoint; uniform int uBays; uniform vec4 uFlood, uFloodK; uniform float uBelow[${MAXBAY}], uPort, uNear; uniform vec4 uTip;      // uBelow: a fire in the scavenge space under a piston, 0 to 1
vec3 fires(vec3 p, vec3 n, out vec3 I, out vec3 dir){
  vec3 M = vec3(0.); I = vec3(0.); dir = vec3(0.); float uk = uTip.w * uTip.w;      // a smaller bore holds a smaller fire
  for (int b = 0; b < uBays; b++) { vec3 c = mix(uGasC[b].rgb * .2, uGlow[b].rgb, uNear); float g = max(c.r, max(c.g, c.b)), x = uBay[b].x;
    if (uBelow[b] > .002 && p.y > uTopDrop - .1 && p.y < uJoint) { vec3 l = vec3(x + .25, uPort - .35, .1) - p; float d2 = dot(l, l) + .05, d = sqrt(d2), f = 2.6 * uBelow[b] / d2 * step(abs(p.x - x), .86); vec3 k = vec3(1., .22, .025), D = l / d; M += k * f * max(dot(n, D), .06); I += k * f * 3.; dir += D * f; }
    if (g * uOpen < .004) continue; float zt = uJoint + .10, zb = uGas[b].x, H = zt - zb;
    vec3 l = vec3(x, uJoint + .15, .98) - p; float d = length(l), cl = max(dot(l, uFlood.xyz) / d, .02), f = 71.6 * uFloodK.x * cl * max(0., 1. - sqrt(1. - min(cl * cl, 1.)) / (cl * uFloodK.y)) / max(d, .4), block = p.y < uTopDrop ? smoothstep(-.25, .15, mix(p.z, .98, (uTopDrop - p.y) / max(l.y, .1))) : step(-.03, p.z); f *= block * (1. - .8 * uNear * step(uTopDrop, p.y)); vec3 D = l / d; I += c * f * 3.14 * (1. - .6 * uNear); dir += D * f * g;
    bool in1 = p.y > zb - .1 && (p.x - x) * (p.x - x) + p.z * p.z < .245 * uk; l = vec3(x, (zb + zt) * .5 + .02, mix(.40, in1 ? -.04 : .20, uNear)) - p; float d2 = dot(l, l) + .015 + .05 * uNear, swing = 1.; if (uNear > 0. && in1) swing += .55 * uNear * uGlow[b].a * cos(3. * (atan(-p.z, p.x - x) - uBay[b].z * 1.9) - 1.2);
    d = sqrt(d2); f = 98.7 * (.45 + .55 * min(1., H / .8)) / d2 * swing * mix(1., in1 ? .20 : .62 / (1. + d2 * 2.6 / uk) * mix(.10, 1., smoothstep(zb - 1.3, zb + .05, p.y)), uNear) * mix(1., uk, uNear); block = p.y < uTopDrop ? smoothstep(-.1, .1, mix(p.z, .4, (uTopDrop - p.y) / max(l.y, .1))) : p.z > -.03 || in1 ? 1. : step(abs(p.x - x), .485) * step(zb - .02, p.y); f *= block; D = l / d; float wrap = in1 && p.y > uJoint + .08 ? .45 * uNear : 0.; M += c * f * max((dot(n, D) + wrap) / (1. + wrap), 0.); I += c * f * 3.14 * (1. - .5 * uNear); dir += D * f * g; }
  dir = normalize(dir + vec3(0., 1e-5, 0.)); M *= uOpen; I *= uOpen; return M; }
`;

export const surfaceVert = /* glsl */`
#if CLIP
#extension GL_ANGLE_clip_cull_distance : require
#endif
precision highp float; precision highp int;
in vec4 aPos; in vec4 aNor; in vec4 aLit; in vec2 iAt;
uniform mat4 viewMatrix, projectionMatrix; uniform vec3 cameraPosition;
uniform vec3 uLo, uSize, uPivot; uniform int uKind; uniform float uRatio;
uniform vec2 uTilt[${MAXBAY}];           // sin, cos of the connecting rod
uniform vec4 uLever[${MAXBAY}];          // sin, cos of the lower and the upper oil lever
uniform vec4 uHot[${MAXBAY}];
uniform vec4 uMatA[${NMAT}], uMatB[${NMAT}], uMatC[${NMAT}];  // colour and roughness; metal, oil film, grain, tool marks; dirt, paint wear, lathe axis, bumps
uniform mat4 uStand; uniform float uHand; uniform float uDrum[8];
uniform float uTurn; uniform vec4 uCut, uLampK[${MAXBAY}]; uniform vec3 uLowOff;      // the caged lamp hangs on its cable and comes down with you

${fires}
out vec3 vPos, vNor, vLoc, vLN, vFM, vFI, vFD; out vec4 vEmit;
flat out vec4 vA, vB, vC, vLamp; flat out int vMat, vBay; out vec2 vUv; out vec4 vLit;
vec3 oct(vec2 e){ vec3 v = vec3(e, 1. - abs(e.x) - abs(e.y)); if (v.z < 0.) v.xy = (1. - abs(v.yx)) * vec2(v.x >= 0. ? 1. : -1., v.y >= 0. ? 1. : -1.); return normalize(v); }
void spin(inout vec3 p, inout vec3 n, vec2 t){ p.yz = vec2(p.y * t.y - p.z * t.x, p.z * t.y + p.y * t.x); n.yz = vec2(n.y * t.y - n.z * t.x, n.z * t.y + n.y * t.x); }
void main(){
  vec3 p = uLo + aPos.xyz * uSize, n = oct(aNor.xy); int bayi = int(iAt.y + .5);
  vMat = int(aPos.w * 65535. + .5); vA = uMatA[vMat]; vB = uMatB[vMat]; vC = uMatC[vMat];
  vLoc = p; vLN = n; vec4 b = uBay[bayi]; vec2 t = uTilt[bayi];
  if (uKind == 1) p.y -= b.y;
  else if (uKind == 2) { p -= uPivot; spin(p, n, vec2(-t.x, t.y)); p += uPivot; p.y -= b.y; }
  else if (uKind == 3 || uKind == 5) { float q = uKind == 3 ? b.z : uTurn; spin(p, n, vec2(sin(q), cos(q))); }
  else if (uKind == 4) p.y -= b.w;
  else if (uKind == 10) { float q = uTurn * uRatio; p -= uPivot; spin(p, n, vec2(sin(q), cos(q))); p += uPivot; }
  else if (uKind == 11) { p -= uPivot; spin(p, n, uLever[bayi].xy); p += uPivot; }
  else if (uKind == 12) { p -= uPivot; spin(p, n, uLever[bayi].zw); p += uPivot; p.y -= b.y; }
  else if (uKind == 13 && p.y < uTopDrop) p += uLowOff;
  if (uKind >= 6 && uKind < 9) { if (uKind == 7) { float s = sin(uHand), c = cos(uHand); p.xy = vec2(p.x * c + p.y * s, p.y * c - p.x * s); n.xy = vec2(n.x * c + n.y * s, n.y * c - n.x * s); }
    else if (uKind == 8) { float q = uDrum[int(iAt.x)], s = sin(q), c = cos(q), z0 = p.z + .0285; p.yz = vec2(p.y * c - z0 * s, z0 * c + p.y * s - .0285); n.yz = vec2(n.y * c - n.z * s, n.z * c + n.y * s); p.x += (iAt.x - 2.5) * .0236; }
    p = (uStand * vec4(p, 1.)).xyz; n = mat3(uStand) * n; }
  else p.x += iAt.x;
  vPos = p; vNor = n; vUv = aLit.xy; vLit = aLit;
  if (uKind == 0 && iAt.y < .5 || uKind == 5) { float m = 1e9; for (int k = 0; k < uBays; k++) { float d = abs(uBay[k].x - p.x); if (d < m) { m = d; bayi = k; } } }
  vBay = bayi; vLamp = uLampK[bayi];
#if CLIP
  gl_ClipDistance[0] = uKind == 0 ? (p.y < uCut.z ? uCut.x : uCut.y) - p.z : 1.;
#endif
  vFM = vFI = vFD = vec3(0.); vEmit = vec4(0.); bool gone = uKind == 13 && (vLoc.y < uTopDrop ? vLamp.x : vLamp.y) < .5;
#if !DEPTH
  vFM = fires(p, n, vFI, vFD);
  if (vMat == 6 || vMat == 14) vEmit = vec4(uHot[bayi].rgb, 0.);    // black body at the computed wall temperature: nothing to see near 400 C
  else if (vMat == 19) { vec4 k = uLampK[bayi]; float w = uKind != 13 ? 26. + 34. * uOpen : p.y < uTopDrop ? k.x : k.y; vEmit = vec4((uKind == 13 ? vec3(1., .505, .132) : vec3(1.2, 1.38, 1.5)) * w, 1.); }
#endif
  if (uKind == 0) { vec3 v = p - cameraPosition; float d = length(v); float t = aNor.w; p += v * (dot(n, v) < 0. ? (.0012 + .010 * t) / d + .0003 : -.006 * t / d); }      // where two solids touch, the face that looks at you yields and the one behind it comes forward: the cut stays whole
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); if (uKind >= 6 && uKind < 9) gl_Position.z = gl_Position.z * .02 - gl_Position.w * .97; if (gone) gl_Position = vec4(2., 2., 2., 1.);
}`;

export const surfaceFrag = /* glsl */`
${head}
#if DEPTH
in vec3 vPos; uniform vec4 uCut; uniform int uKind; out vec4 frag; void main(){ frag = vec4(1.);
#if !CLIP
  if (uKind == 0 && vPos.z > (vPos.y < uCut.z ? uCut.x : uCut.y)) discard;
#endif
}
#else
in vec3 vPos, vNor, vLoc, vLN, vFM, vFI, vFD; in vec4 vEmit; flat in vec4 vA, vB, vC, vLamp; flat in int vMat, vBay; in vec2 vUv; in vec4 vLit; 
out vec4 frag; uniform sampler2D uSigns; uniform float uTop, uFlip, uTime, uWet;
uniform int uKind; uniform vec3 cameraPosition; uniform vec4 uCut, uCap, uMan; uniform vec3 uCapDir, uLowAt, uHighAt, uDoorAt, uBlock; uniform float uDeep;
${PRINT}${light}${fires}
uniform sampler2D uStamp;
float stamp(vec2 p, float px){ vec2 t = p / .001; bool in1 = true; float k = .001; if (p.y < .056) { if (t.x > 122.) { t.x -= 122.; in1 = t.x < 60.; t += vec2(float(vBay) * 62. - 0., 64.); } }      // letters punched into the face: CYL and the number, TOP, pin and rod length
  else if (p.y < .108) { k = .00085; t = vec2(p.x, p.y - .058) / k; in1 = t.x < 122.; t.x += 130.; } else { k = .00060; t = vec2(p.x, p.y - .112) / k; in1 = t.x < 330. && t.y < 62.; t.x += 260.; }
  return in1 ? textureLod(uStamp, t / vec2(1024., 128.), max(0., log2(px / k) - 1.3)).r : 0.; }
void lamp(vec3 at, vec3 col, float I, float rad, vec3 P, vec3 N, vec3 R, vec3 Rc, float s, float sc, inout vec3 M, inout vec3 sp, inout vec3 co, float diff, float sh){ vec3 l = at - P; float d2 = dot(l, l) + .004, d = sqrt(d2); l /= d; float nl = max(dot(N, l), 0.); I *= sh / d2; M += col * (I * nl / PI * diff); float g = smoothstep(0., .1, nl) * I; rad /= d; sp += col * min(g * lobe(R, l, s, rad), 60.); co += col * min(g * lobe(Rc, l, sc, rad), 90.); }
void main(){
  vec3 V = cameraPosition - vPos, P = vPos; float dist = length(V); V /= dist; bool front = gl_FrontFacing == (uFlip < .5);
  float zc = P.y < uCut.z ? uCut.x : uCut.y; bool sec = uKind == 0;
#if !CLIP
  if (sec && P.z > zc) discard;
#endif
  vec3 c = vA.rgb, Ng = normalize(vNor), Lp = vLoc; float r = vA.w, me = vB.x, film = vB.y, grain = vB.z, tool = vB.w, dirty = vC.x, bumpy = vC.w, open = vLit.a, sky = vLit.r; vec3 fM = vFM, fI = vFI, fD = vFD; bool cap = false;
  if (sec && !front && cameraPosition.z > zc) { cap = true; P = cameraPosition - V * ((cameraPosition.z - zc) / V.z); Lp = P; Ng = vec3(0., 0., 1.); dist = length(cameraPosition - P); fM = fires(P, Ng, fI, fD); open = sky = 1.; }      // looking into a cut solid: show the painted section face
  else if (!front) Ng = -Ng;
#if GRATE
  if (vMat == 10) { float ay = abs(vLN.y); if (ay > .7) { vec2 g = abs(fract(vec2(vLoc.x * 10., vLoc.z * 28.)) - .5); if (g.x < .43 && g.y < .36 && dist < 14.) discard; if (dist >= 14.) c *= .4; } }
#endif
#if SIGN
  c = texture(uSigns, vUv).rgb; c *= c; dirty = .2; open = sky = 1.;
#endif
  vec3 q = Lp + vec3(float(vBay) * 1.37, float(uKind) * .77, 0.); vec4 n1 = texture(uNoise, q * .19), n2 = texture(uNoise, q * .93); vec3 bump = vec3(0.); float px = dist * .0012;
#if RICH
  vec4 n3 = texture(uNoise, q * 5.1); float fineOn = smoothstep(.02, .004, px);
#else
  vec4 n3 = n2; float fineOn = 0.;
#endif
  float mid = n2.r, big = n1.r, dirt, coat = 0., rc = .06, ground = 0.; vec3 bc = vec3(0.);
  if (cap) {                              // red lead, brushed on by hand, the draughtsman's hatch scribed through it
    float h = abs(fract((P.x + P.y) * 13.) - .5), line = smoothstep(.05, .02, h) * smoothstep(.03, .01, px); float brush = texture(uNoise, vec3(P.x * 5.3 + P.y * .7, P.y * .9, P.x * .31 + P.y * .17)).r, saw = texture(uNoise, vec3(P.x * .23, P.y * 21., P.x * .11)).a; c = vec3(.25, .024, .015) * mix(.62, 1.25, smoothstep(.35, .65, big * .6 + brush * .4)); c *= 1. - .30 * line; c = mix(c, vec3(.13, .11, .10), smoothstep(.60, .72, brush * .7 + n3.r * .3) * .4 * fineOn); c = mix(c, vec3(.020, .0105, .004), smoothstep(.60, .82, mid) * .6); c *= (1. - .72 * uNear) * mix(1., .72 + .56 * saw, fineOn); r = .66 + .25 * (brush - .5); me = 0.; bump = vec3((brush - .5) * .10, (saw - .5) * .10, 0.) * fineOn;
  } else if (me > .9) {                   // cut or ground steel under oil: rings of the tool round its axis, a dark film lying in patches and corners
    dirt = clamp(max(smoothstep(.55, .86, mid * .62 + big * .38) * .55, smoothstep(.75, .2, open)) * dirty, 0., 1.);
    c *= mix(.86, 1., smoothstep(.35, .65, big)); c = mix(c, mix(vec3(.10, .062, .03), vec3(.13, .12, .105), uShut), dirt * mix(1., .55, uShut));
#if RICH
    float ax = vC.z < .5 ? Lp.x : vC.z < 1.5 ? Lp.y : dot(Lp, vec3(.31, .87, .39)); float a = texture(uNoise, vec3(ax * 9., .31, .7)).a, a2 = texture(uNoise, vec3(ax * 31., .77, .2)).a, on = smoothstep(.0045, .0008, px); r += (a - .5) * .16 * on; bump = (vC.z < .5 ? vec3(1., 0., 0.) : vC.z < 1.5 ? vec3(0., 1., 0.) : vec3(.31, .87, .39)) * ((a2 - .5) * tool * on);
#endif
    r += .12 * (mid - .35); coat = film * uWet; bc = (n2.gba - .5) * .035 + (n1.gba - .5) * .05;
#if RICH
    if (uShut > .01 && uKind > 0 && uKind < 3) { vec3 u = vec3(Lp.x * 1.25 + Lp.z * .9, Lp.y * .42 + uTime * .3, Lp.z * 1.25 - Lp.x * .5); vec4 w = texture(uNoise, u), w2 = texture(uNoise, u * vec3(2.3, 2.1, 2.3) + .4); float sheet = smoothstep(.46, .56, w.r * .65 + w2.r * .35) * uShut;      // clear oil in sheets with an edge, sliding down
      float rim = sheet * (1. - sheet) * 4.; c *= 1. - .16 * sheet - .30 * rim; bc = mix(bc, (w.gba - .5) * .42 + (w2.gba - .5) * .16, uShut); bc += (w2.gba - .5) * rim * .8; coat = max(coat, uShut * mix(.45, 1.6, sheet)); rc = .035; r = mix(r, r * .85, sheet);
      if (uKind == 1 && vMat == 8) { c = vec3(.25, .25, .243); r = .40 + .05 * (n3.r - .5); bump *= .5; coat *= .6; }      // white metal, dull grey
      if (uKind == 2 && vMat == 26 && Lp.y > uBlock.x - .01 && Lp.y < uBlock.x + .706 && (abs(vLN.y) < .3 || vLN.y > .8)) { float gy = texture(uNoise, vec3(Lp.x * .06 + Lp.z * .05, Lp.y * 23., .37)).a, gf = texture(uNoise, vec3(Lp.x * .21, Lp.y * 71., .11)).a; c = mix(vec3(.60, .61, .62), c, .16) * (.97 + .06 * smoothstep(.006, .001, px) * (gf - .5)); r = .235 + .05 * (gy - .5) * on; me = .96; ground = .55 + .9 * gf * smoothstep(.006, .001, px) + .45 * (1. - smoothstep(.001, .006, px)); bump = vec3(0., (gf - .5) * .035 + (gy - .5) * .018, 0.) * on;      // ground across the way it travels
        if (Lp.z > .55) { vec2 o1 = Lp.xy - vec2(0., uBlock.x + .349), o2 = Lp.xy - vec2(.088, uBlock.x + .349), oo = length(o1) - .030 < length(o2) - .022 ? o1 : o2; float h = min(length(o1) - .030, length(o2) - .022);
          if (abs(vLN.z) < .6 && h < .004) { c = vec3(.03); r = .5; coat = 0.; open = 0.; sky = .04; bump = vec3(0.); }      // down the oil hole it is dark
          else if (abs(vLN.z) > .8) { vec2 e = vec2(uBlock.y - abs(Lp.x), min(Lp.y - uBlock.x, uBlock.x + .696 - Lp.y)); float ed = min(e.x, e.y), be = smoothstep(.0165, .0145, ed); bump += be * .62 * (e.x < e.y ? vec3(sign(Lp.x), 0., 0.) : vec3(0., sign(Lp.y - uBlock.x - .348), 0.)); c = mix(c, vec3(.74, .74, .73), be); r = mix(r, .17, be); c *= 1. - .45 * smoothstep(.0022, .0, abs(ed - .0165));      // bevel, bright from the wheel
            float bu = smoothstep(.0145, .0135, h); c = mix(c, vec3(.70, .44, .15), bu); r = mix(r, .16, bu); bump += bu * vec3(normalize(oo), 0.) * mix(-.7, .55, smoothstep(.001, .012, h)); c *= 1. - .8 * smoothstep(.0025, .0, abs(h - .0150)); c *= 1. - .35 * smoothstep(.05, .015, h) * (1. - bu);      // brass bush pressed into the hole
            vec2 sp2 = vec2(Lp.x + uBlock.y - .055, uBlock.x + .640 - Lp.y); if (sp2.x > 0. && sp2.y > 0. && sp2.x < .24 && sp2.y < .17) { float hh = stamp(sp2, px), k = .0011; bump += vec3(stamp(sp2 + vec2(k, 0.), px) - stamp(sp2 - vec2(k, 0.), px), stamp(sp2 - vec2(0., k), px) - stamp(sp2 + vec2(0., k), px), 0.) * .8; c = mix(c, vec3(.03, .028, .025), hh); r = mix(r, .5, hh); coat *= 1. - hh; }
            vec2 a = Lp.xy - vec2(-.27, uBlock.x + .20), d = vec2(.931, .365), a3 = Lp.xy - vec2(.14, uBlock.x + .52), d3 = vec2(.81, -.586); float wd = max(.0009, px * .6), kk = smoothstep(wd, 0., abs(a.x * d.y - a.y * d.x)) * step(0., dot(a, d)) * step(dot(a, d), .17) + smoothstep(wd, 0., abs(a3.x * d3.y - a3.y * d3.x)) * step(0., dot(a3, d3)) * step(dot(a3, d3), .10); c = mix(c, vec3(.78), kk * .5); bump += vec3(.0, .25, 0.) * kk; } }
        if (vLN.y > .8 && Lp.y > uBlock.x + .68) { float ad = length(abs(Lp.xz) - vec2(.218, .519)); sky *= mix(.12, 1., smoothstep(.100, .19, ad)); open *= mix(.3, 1., smoothstep(.10, .17, ad)); } } }      // the washer's shadow
#endif
  } else {                                // paint: slow drift of colour, oil that ran down the plate, dirt in the corners, skin of the casting
    float run = texture(uNoise, vec3(q.x * .8, q.y * .05, q.z * .8)).r, st = smoothstep(.50, .72, run * .72 + big * .28 + .06 * smoothstep(3., -2.4, P.y)); dirt = clamp(max(st * .75, smoothstep(.95, .35, open + (mid - .5) * .5)) * dirty + uShut * (.18 + .75 * smoothstep(.40, .72, run * .6 + big * .4)), 0., 1.);
    c *= mix(.82, 1.10, smoothstep(.3, .7, big)); c *= 1. - .11 * smoothstep(.45, .75, mid); c = mix(c, vec3(.020, .0105, .004), dirt); r = clamp(r + (mid - .5) * .35 - .22 * dirt, .08, 1.); coat = dirt * mix(.6, .4, uShut) * film; rc = mix(.12, .24, uShut); r = max(r, .40 * uShut); bump = ((n2.gba - .5) * .12 * bumpy + (n3.gba - .5) * .22 * bumpy * fineOn) * mix(1., .35, uShut);
  }
  if (vMat == 5) { float top = smoothstep(uTop, uTop + .04, vLoc.y); c = mix(c, vec3(.05, .042, .036), top * .85); r = mix(r, .6, top); coat *= 1. - top; }      // dry and dark above the turn of the rings
  else if (vMat == 6 || vMat == 14) { vec2 q2 = vLoc.xz; float rad = length(q2) / .48, an = atan(q2.y, q2.x), comb = texture(uNoise, vec3(q2 / max(length(q2), .02) * .9, rad * .22 + float(vBay) * .37)).g * smoothstep(.10, .45, rad) + .5 * smoothstep(.45, .10, rad), lobe3 = .5 + .5 * cos(3. * an + 1.2 + rad * 1.4), ash = texture(uNoise, q * 2.7).b;
    float s = clamp(.92 - .55 * smoothstep(.10, .85, rad) - .38 * lobe3 * smoothstep(.2, .55, rad) + .55 * (comb - .5) + .30 * (ash - .5), 0., 1.); s = s * s * (3. - 2. * s); vec3 h = mix(mix(vec3(.13, .10, .085), vec3(.20, .125, .065), smoothstep(.40, .72, rad)), vec3(.13, .12, .14), smoothstep(.80, .97, rad));
    c = mix(h, vec3(.014, .012, .011), s * .92); c = mix(c, vec3(.16, .145, .125), smoothstep(.62, .85, ash) * .22 * s); if (abs(vLN.y) < .5) c = mix(vec3(.20, .16, .14), vec3(.03), dirt * .8); r = .42 + .42 * s; me = .85 - .8 * s; coat = 0.; bump = (n3.gba - .5) * .16; }
  if (sec && !cap && front && zc - P.z < .007 && px < .0045 && cameraPosition.z > zc) { c = vec3(.62, .60, .57); r = .32; me = 1.; coat = 0.; open = sky = 1.; Ng = normalize(Ng + vec3(0., 0., 1.)); }      // the bevel the saw left
  float he = uKind == 9 && (vMat == 16 || vMat == 17 || vMat == 18 || vMat == 22 || vMat == 29 || vMat == 30) ? uShut : 0.;
  vec3 dye = c; float fold = .5;
  if (he > 0.) {      // whoever stands there is a dark shape against his own lamp: worn cloth in folds, grease on it, a scuffed helmet
    vec4 f1 = texture(uNoise, vec3(vLoc.x * 1.1 + vLoc.y * .5, vLoc.y * .55, vLoc.z * 1.1)), f2 = texture(uNoise, vec3(vLoc.x * 2.9 - vLoc.y * 1.2, vLoc.y * 1.7, vLoc.z * 2.9)); bool cloth = vMat == 16 || vMat == 29; fold = f1.r * .6 + f2.r * .4;
    if (cloth) { bump += ((f1.gba - .5) * vec3(1.05, .40, 1.05) + (f2.gba - .5) * .46) * he; c *= mix(1., .75 + .4 * smoothstep(.3, .75, fold), he); c = mix(c, vec3(.05, .043, .035), .3 * smoothstep(.5, .75, f2.r) * he); }
    c = mix(c, vMat == 29 ? c * vec3(.22, .30, .8) + .006 : vMat == 18 ? c * .34 : vMat == 17 ? c * .5 : c * .42, he); r = vMat == 18 ? .30 + .25 * (n3.r - .3) : r; coat *= 1. - he; }
  r = clamp(r, .05, 1.); vec3 N = normalize(Ng + bump), Nc = normalize(Ng + bc); float nv = clamp(dot(N, V), .03, 1.), nc = clamp(dot(Nc, V), .03, 1.);
  vec3 R = reflect(-V, N), Rc = reflect(-V, Nc); R += Ng * max(0., .02 - dot(R, Ng)); float al = r * r, s = max(1.7 * al, .012), sc = 1.7 * rc * rc + .004;
  vec3 F0 = mix(vec3(.04), c, me); float fr = pow(1. - nv, 5.), rough1 = 1. - r; vec3 F = F0 + (max(vec3(rough1), F0) - F0) * fr * .8; F *= 1. - .25 * al; float Fc = coat * (.036 + .964 * pow(1. - nc, 5.));
  // light
  float sh = shade(P, Ng, gl_FragCoord.xy); vec3 M, sp, co; panels(P, N, R, Rc, s, sc, uShadeK.w < 1.5 ? sh : 1., M, sp, co);
  vec3 amb = vol(P, N), ar = vol(P, normalize(R)), pr = max(env(P, R, 1.), vec3(1e-3)); float ao = mix(1., sky, .85), so = clamp(ao * ao * 1.2, 0., 1.);
  vec3 ratio = clamp(ar / pr, 0., 2.5); M += amb * ao; vec3 e = env(P, R, r); sp += mix(e * mix(vec3(1.), ratio, .7), ar, smoothstep(.35, .8, r)) * so;
  if (coat > 0.) co += env(P, Rc, rc) * mix(vec3(1.), ratio, .7) * so;
  if (me > .75 && uKind > 0 && uKind < 3) { sp = mix(sp, vec3(dot(sp, vec3(.30, .50, .20))), .72 * uShut); co = mix(co, vec3(dot(co, vec3(.30, .50, .20))), .5 * uShut); }      // steel is grey: only the lamp itself is amber in it
  vec3 ll = vec3(uBayX(vBay), 0., 0.) + uLowAt - P; float nearLamp = dot(ll, ll); nearLamp /= nearLamp + .34;      // what almost touches the lamp does not burn out
  if (vLamp.x > 0. && P.y < uTopDrop) lamp(vec3(uBayX(vBay), 0., 0.) + uLowAt, mix(vec3(1., .505, .132), vec3(1., .70, .42), uShut * step(.75, me)), vLamp.x * .0796 * mix(1., nearLamp, uShut), .045, P, N, R, Rc, s, sc, M, sp, co, vLamp.z, uShadeK.w > 1.5 && abs(uBayX(vBay) - uBayAt) < .1 ? sh : 1.);
  if (vLamp.y > 0.) lamp(vec3(uBayX(vBay), 0., 0.) + uHighAt, vec3(1., .505, .132), vLamp.y * .0796, .045, P, N, R, Rc, s, sc, M, sp, co, vLamp.w, 1.);
  if (uLift > 0. && uKind != 9) { float g = uLift * mix(.35, 1., ao) * (.30 + .70 * nv); M += vec3(.88, .95, 1.) * .027 * g; sp += vec3(.88, .95, 1.) * (vMat == 5 ? .030 : .0095) * g; }      // a phone in daylight: a soft light from the visitor's side opens what the lamps leave black
  if (he > 0.) { M *= mix(1., .22, he); sp *= mix(1., .35, he); }
  vec3 edge = vec3(0.); if (he > 0. && uMan.w > 0.) { vec3 ml = uMan.xyz - P, bl = uMan.xyz + vec3(.46, .30, -.30) - P; float m2 = dot(ml, ml), b2 = dot(bl, bl); ml /= sqrt(m2); bl /= sqrt(b2);      // the rim his lamp draws round him, in the colour of what he wears and broken by its folds; and what the bright block sends back over his shoulder
    edge = (vMat == 18 ? vec3(.30, .31, .32) : vMat == 17 ? dye * vec3(1.15, .85, .70) : dye * vec3(.95, 1., 1.05) + .03) * uMan.w * he * .115 / (m2 + .55) * pow(1. - nv, 2.2) * smoothstep(-.35, .75, dot(N, ml)) * mix(1., .12 + 1.75 * smoothstep(.40, .60, fold), vMat == 18 || vMat == 17 ? 0. : 1.); edge /= 1. + edge * .55;
    M += vec3(.90, .95, 1.) * uMan.w * he * .20 * max(dot(N, bl) * .75 + .25, 0.) / (b2 + .45); }
  if (uMan.w > 0.) { float mk = uMan.w; if (uShut > .5) { vec3 ml = uMan.xyz - P; float m2 = dot(ml, ml); mk *= m2 / ((m2 + .5) * (1. + m2 * .05)) * (he > 0. ? (vMat == 17 ? .035 : .026) : uKind == 9 ? .13 : uKind >= 6 && uKind < 9 ? .03 : vMat == 8 || uKind == 1 && vMat == 3 ? .13 : uKind == 1 || uKind == 2 ? 1.3 : .20); }      // the mate's lamp is for the running gear
    lamp(uMan.xyz, vec3(.8, .92, 1.), mk, .05, P, N, R, Rc, s, sc, M, sp, co, uKind == 9 || uShut > .5 ? 1. : .3, 1.); }
  if (uShut > .01 && P.y < uTopDrop) lamp(uDoorAt, vec3(.50, .72, 1.), 2.4 * uShut * mix(smoothstep(.5, 2.1, P.y), 1., uDeep) * (me > .9 ? 1. : .6) * mix(.2, 1., sky), .40, P, N, R, Rc, s, sc, M, sp, co, me > .9 ? 0. : 1., 1.);      // night through an open crankcase door on the far side
#if RICH
  if (ground > 0.) { vec3 T = abs(Ng.x) > .7 ? vec3(0., 0., 1.) : normalize(vec3(1., 0., 0.) - Ng * Ng.x), B = cross(Ng, T); float nw = clamp(dot(Ng, V), .08, 1.);      // ground across: every lamp stands in the steel as an upright band
    for (int k = 0; k < 3; k++) { vec3 l = (k == 0 ? uMan.xyz : k == 1 ? uCap.xyz : vec3(uBayX(vBay), 0., 0.) + uLowAt) - P; float d2 = dot(l, l), I = k == 0 ? uMan.w * .62 : k == 1 ? uCap.w * .32 : vLamp.x * .0796 * .4; l /= sqrt(d2); float nl = dot(Ng, l); if (nl <= .01 || I <= 0.) continue; vec3 h = normalize(l + V); float hn = dot(h, Ng), hx = dot(h, T) / hn, hy = dot(h, B) / hn;
      sp += (k == 0 ? vec3(.8, .92, 1.) : k == 1 ? vec3(1., .96, .90) : vec3(1., .62, .30)) * I / (d2 + .35) * sqrt(nl / nw) * ground * (exp(-hx * hx / .009 - hy * hy / .30) * 1.1 + exp(-hx * hx / .10 - hy * hy / .40) * .11); } }
#endif
  if (uCap.w > 0.) lamp(uCap.xyz, vec3(1., .96, .90), uCap.w * (.05 + .95 * smoothstep(.50, .97, dot(-V, uCapDir))) * dist * dist / ((dist * dist + .7) * (1. + dist * dist * dist * dist * .03)) * (uKind >= 6 && uKind < 9 ? .10 : 1.) * (1. - .94 * he), .05, P, N, R, Rc, s, max(sc, .02), M, sp, co, 1., 1.);
  { float low = mix(.35, 1., smoothstep(-1.9, -.9, P.y)); fM *= low; fI *= low; }      // the running gear stands between the flood and the foot of the engine
  M += fM * ao; { float g = smoothstep(0., .15, dot(N, fD)); sp += fI * g * lobe(R, fD, s, .16) * .32 * ao; co += fI * g * lobe(Rc, fD, sc, .16) * .32 * ao; }
  vec3 col = c * (1. - me) * M + sp * F * (1. - Fc) + co * Fc + edge + vEmit.rgb;
  if (uKind == 3 || uKind == 5 || uKind == 10) col *= mix(1., mix(uKind == 3 ? .52 : .26, 1., uDeep), uShut);      // seen from the crosshead the webs and wheels behind stay back; down at the crank they come forward
  if (!(col.r + col.g + col.b < 1e6)) col = vec3(0.);
  frag = vec4(uGlass > .5 ? print(col) : min(col, vec3(200.)), 1.);
}
#endif`.replace('void lamp(', `float uBayX(int b){ return uBay[b].x; }\nvoid lamp(`);

// The hall: walls, ribs and deckhead carry the light Cycles worked out for them, the fires are added live. The floor is wet steel plate and mirrors the engine.
export const roomVert = /* glsl */`
precision highp float; precision highp int; in vec3 position, normal; in vec2 uv; in float layer; uniform mat4 viewMatrix, projectionMatrix; out vec3 vP, vN; out vec2 vUv; flat out int vL;
void main(){ vP = position; vN = normal; vUv = uv; vL = int(layer + .5); gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`;
export const roomFrag = /* glsl */`
${head}
in vec3 vP, vN; in vec2 vUv; flat in int vL; out vec4 frag; uniform sampler2D uRoomTex, uOil, uMirror; uniform vec3 cameraPosition; uniform vec4 uMan; uniform vec4 uMirrorK, uAtlas[5];
${PRINT}${light}${fires}
vec3 room(vec2 u, int l){ vec4 a = uAtlas[l]; vec3 t = texture(uRoomTex, a.xy + clamp(u, .002, .998) * a.zw).rgb; return t * t * t * 2.; }
void main(){ vec3 N = normalize(vN), I, D, M = fires(vP, N, I, D), V = cameraPosition - vP; float dist = length(V); V /= dist; vec3 b = room(vUv, vL), col;
  if (vL < 4) { vec3 alb = vL == 3 ? vec3(.040, .049, .049) : vec3(.17, .20, .19); float g = clamp(texture(uNoise, vP * vec3(.09, .03, .09)).r * 1.6 - .1, .25, 1.); float edge = abs(N.y) > .5 && vL < 3 ? .6 : 1.; col = b * edge + alb * g * M * .8; }
  else { vec4 o = texture(uOil, vUv); float pool = o.r, r = o.g; vec4 n = texture(uNoise, vP.xzx * vec3(.31, .31, .0)), n2 = texture(uNoise, vec3(vP.xz * 2.3, .4)); vec2 w = (n.gb - .5) * .0035 + (n2.gb - .5) * mix(.012, .0012, pool);
    vec3 Nf = normalize(vec3(w.x, 1., w.y)); float nv = max(dot(Nf, V), .02), F = .04 + .96 * pow(1. - nv, 5.); F = mix(F * mix(.25, .8, smoothstep(.5, .2, r)), F * 1.6, pool);
    vec2 s = gl_FragCoord.xy * uMirrorK.xy + w * vec2(1.6, 3.) / max(dist * .12, .4) * 1.; vec3 m = uMirrorK.z > .5 ? textureLod(uMirror, s, mix(2.6 + 8. * r, .4, pool)).rgb : env(vP + vec3(0., .3, 0.), reflect(-V, Nf), r) ;
    vec3 M2 = M; if (uMan.w > 0.) { vec3 l = uMan.xyz - vP; float d2 = dot(l, l); M2 += vec3(.8, .92, 1.) * uMan.w * l.y / (sqrt(d2) * d2 * PI) * .0; }
    col = mix(vec3(.045), vec3(.004, .003, .002), max(pool, smoothstep(.45, .25, r))) * (b + M2) + m * min(F, 1.); }
  frag = vec4(uGlass > .5 ? print(col) : min(col, vec3(200.)), 1.);
}`;

export const gasVert = /* glsl */`
precision highp float; precision highp int;
in vec3 position; in vec2 iAt; uniform mat4 viewMatrix, projectionMatrix; uniform vec4 uGas[${MAXBAY}], uGasC[${MAXBAY}], uJet[${MAXBAY}], uBay[${MAXBAY}], uHeat[${MAXBAY}]; uniform float uBore, uRoof;
out vec3 vW; flat out vec4 vG, vC, vJ, vH; flat out float vX, vDeg;
void main(){ int b = int(iAt.y + .5); vG = uGas[b]; vG.y = uRoof; vC = uGasC[b]; vJ = uJet[b]; vH = uHeat[b]; vX = iAt.x; vDeg = degrees(uBay[b].z); vec3 p = position; p.xz *= uBore; p.y = mix(vG.x, vG.y, p.y); p.x += iAt.x; vW = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); if (vC.a < .004 && vJ.x <= 0.) gl_Position = vec4(2., 2., 2., 1.); }`;

// Gas between crown and cover. From outside it is the still's: colour of a black body at the computed flame temperature, thickness the burned share, a ragged sheet under the cover.
// From inside the engine it is soot that glows. Three sprays leave the rim, the swirl bends them round the bore, and what you see is worked out along the line of sight: every bit of soot gives light by its own
// temperature (Wien at 0.62 um, nothing folded) and hides what lies behind it. uHeat: gas K, burned gas K, heat release against its peak, burned share, all from the computed cycle.
export const gasFrag = /* glsl */`
${head}
in vec3 vW; flat in vec4 vG, vC, vJ, vH; flat in float vX, vDeg; out vec4 frag;
uniform vec3 cameraPosition; uniform sampler3D uNoise; uniform float uBore, uTime, uCutZ, uJoint, uNear; uniform vec2 uInj; uniform vec4 uTip; uniform int uSteps;      // uTip: radius of the three nozzles, their height over the joint, holes in each, bore against .96 m
${PRINT}
float ramp(float v, float a, float b){ return smoothstep(0., 1., (v - a) / (b - a)); }
float wien(float T){ return exp(21000. * (1. / 2650. - 1. / T)); }
vec3 hue(float T){ return vec3(1., clamp(.079 + .000235 * (T - 1000.), .03, .62), max(.006, .014 + .00008 * (T - 2000.))); }      // the planck table of light.js as two straight lines
void main(){
  vec3 ro = cameraPosition - vec3(vX, 0., 0.), rd = normalize(vW - cameraPosition);
  float A = dot(rd.xz, rd.xz), Bq = dot(ro.xz, rd.xz), Q = Bq * Bq - A * (dot(ro.xz, ro.xz) - uBore * uBore); if (Q < 0.) discard; Q = sqrt(Q);
  float t0 = max((-Bq - Q) / A, 0.), t1 = (-Bq + Q) / A; float ya = (vG.x - ro.y) / rd.y, yb = (vG.y - ro.y) / rd.y; t0 = max(t0, min(ya, yb)); t1 = min(t1, max(ya, yb)); if (t1 <= t0) discard;
  float dith = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))) + texelFetch(uNoise, ivec3(ivec2(gl_FragCoord.xy) & 63, 5), 0).a * 5.3), top = vG.y, H = top - vG.x; vec3 em = vec3(0.); float tr = 1.;
#if RICH
  if (uNear > .001) {
    t0 = max(t0, t0 + max(0., (ro.z + rd.z * t0 - .30) / max(-rd.z, .02)));      // nothing burns in front of the cut
    if (t1 > t0) { const int N = 40; float dt = (t1 - t0) / float(N), t = t0 + dt * dith, age = vDeg - uInj.x, after = max(age - uInj.y, 0.), lit = smoothstep(.0, .05, vH.w), burn = vH.z, turn = radians(vDeg) * 1.9, reach = 1.72 * sqrt(clamp(age / 21., 0., 1.)) + .030 * max(age - 21., 0.), tail = .042 * after, grow = min(after, 40.) * .0022, open = smoothstep(.2, .9, H);
      if (age > 0. && after <= 0.) { float J = 0., u = uTip.w, L = u * mix(.40 * sqrt(min(age / 5., 1.)), .17, smoothstep(.1, .6, burn));      // the fuel itself, one thin spray from every hole of the three valves: how near the line of sight passes to it
        for (float k = 0.; k < 3.; k++) { float a = 1.5708 + 2.0944 * k; vec3 o = vec3(cos(a) * uTip.x, uJoint + uTip.y, -sin(a) * uTip.x), w0 = ro - o; for (float h = 0.; h < uTip.z; h++) { float f = h / max(uTip.z - 1., 1.); vec3 D = normalize(vec3(-sin(a) - cos(a) * (.10 + 1.0 * f), -.10 - .26 * abs(f - .5), -cos(a) + sin(a) * (.10 + 1.0 * f)));
          float b = dot(rd, D), d0 = dot(rd, w0), v = clamp((dot(D, w0) - b * d0) / max(1. - b * b, 1e-3), 0., L), z = b * v - d0, w = u * .0035 + v * .060; vec3 q = w0 + rd * z - D * v; if (z > t0 && z < t1) J += exp(-dot(q, q) / (w * w)) * smoothstep(L, L * .35, v) * u * .010 / (w + u * .006); } }
        em += (vec3(.92, .96, 1.) * .16 + hue(2300.) * .5 * burn) * (1. - exp(-J * 1.6)); tr *= exp(-J * 1.6); }
      for (int i = 0; i < N; i++) { vec3 p = ro + rd * t; t += dt; float R = p.y > uJoint ? mix(uBore, .28, clamp((p.y - uJoint) / max(top - uJoint, .01), 0., 1.)) : uBore, r = length(p.xz); if (r > R || p.z > .30) continue;
        float ph = atan(-p.z, p.x), u = (ph - turn - (R - r) * .9) / 6.28319, y = p.y - uJoint; vec4 n1 = texture(uNoise, vec3(u, r * 1.5, y * 1.9 + vX)), n2 = texture(uNoise, vec3(u * 2., r * 4.7 + .3, y * 5.3)), n3 = texture(uNoise, vec3(u * 4., r * 11.7, y * 12.7));
        float streak = smoothstep(.34, .72, n1.r * .40 + n2.g * .36 + n3.g * .24), an = mod(ph - 1.5708, 2.0944), D = 0., S = 0.;
        for (int k = 0; k < 2; k++) { float d = an + 2.0944 * float(k); if (d > reach + .9) break; float wd = .030 + .085 * min(d, 1.1) + grow; vec2 q = vec2(r - (uTip.x - .30 * d * exp(-1.05 * d)) + .05 * open * smoothstep(0., .5, d), (y - (uTip.y - .035 * d - .26 * max(H - .2, 0.) * smoothstep(0., .5, d))) / (1. + 1.6 * open)) + (n1.gb - .5) * wd * 1.5 + (n2.ba - .5) * wd * .5;
          float g = dot(q, q) / (wd * wd), tip = smoothstep(reach + .12, reach - .45, d + (n1.r - .5) * .9), end = smoothstep(tail - .10, tail + .40, d + (n1.g - .5) * .5); D += exp(-g * .85) * tip * end * smoothstep(.10, .42, d); S += exp(-g * .30) * smoothstep(reach + .75, reach + .1, d) * smoothstep(.45, 1.2, d);  }
        float soft = smoothstep(.26, -.06, p.z) * smoothstep(R, R - mix(.05, .24, smoothstep(-.08, .10, p.z)), r) * smoothstep(top, top - .05, p.y), f = D * mix(.10, 1.7, streak * streak), T = mix(vH.x * 1.12, vH.y, smoothstep(.04, .62, f)) - 640. * smoothstep(.50, 1.05, D) * (1. - streak * streak);
        float k1 = f * (1.2 + 9. * burn) * lit * soft, k2 = S * (1.4 + 4.6 * (1. - streak)) * lit * soft * smoothstep(75., 30., vDeg), k3 = lit * soft * .55 * mix(.5, 1.4, n1.r) * smoothstep(1.3, .1, (top - p.y) / (H + .15)), Th = mix(vH.x, vH.y, .30);
        em += tr * dt * 48. * (k1 * wien(T) * hue(T) + k2 * wien(1500.) * hue(1500.) * smoothstep(.0, .3, burn + .1) + k3 * (wien(Th) * hue(Th) + vec3(1., .10, .006) * .0011 * smoothstep(135., 70., vDeg))) ; tr *= exp(-dt * (k1 + k2 + k3 * .5)); }
      em *= uNear; tr = mix(1., tr, uNear); } }
#endif
  if (uNear < .999) { float soot = clamp(vC.a / 1.1 - .25, 0., .995), burn = clamp((-log(1. - soot) - .35 * exp(-vDeg / 45.)) / 2.5, 0., 1.), burning = min(1., burn * 1.6), g = max(vC.r, max(vC.g, vC.b)); vec3 inner = vC.rgb / max(g, 1e-4), outer = inner * vec3(1., .45, .18), e1 = vec3(0.); g *= .2;
    float n = float(uSteps), dt = (t1 - t0) / n, t = t0 + dt * dith, sw = vJ.w * .25, tr1 = 1.; mat2 m = mat2(cos(sw), -sin(sw), sin(sw), cos(sw));
    for (int i = 0; i < 24; i++) { if (i >= uSteps) break; vec3 p = ro + rd * t; t += dt; float R = p.y > uJoint ? mix(uBore, .28, clamp((p.y - uJoint) / max(top - uJoint, .01), 0., 1.)) : uBore, rad = length(p.xz) / R; if (rad > 1.) continue;
      vec3 s = vec3(m * p.xz, p.y + vJ.z * .15).xzy; float f = texture(uNoise, s * .52 + vX).r * .62 + texture(uNoise, s * 1.9 + .37).r * .38; float body = ramp(rad - 2.4 * (f - .5), 1.02, .45), down = (top - p.y) / (.20 + .55 * (1. - burning) + .35 * H), core = exp(-pow(max(down, 0.), 1.4)), hot = body * (core * (.45 + .55 * burning) + .55 * (1. - burning));
      float den = (ramp(f, .42, .62) * .6 + ramp(rad, .6, .98) * .7) * (.15 + 3.2 * soot); e1 += tr1 * mix(outer, inner, ramp(hot, .05, .7)) * pow(hot, 1.35) * 90. * g * dt; tr1 *= exp(-den * dt); }
    float far = RICH == 1 ? 1. - uNear : 1.; em += e1 * far; tr *= mix(1., tr1, far); }
  if (uGlass > .5) { vec3 o = print(em); frag = vec4(o, clamp(max(o.r, 1. - tr) * .8, 0., 1.) * (1. - tr * .6)); } else frag = vec4(min(em, vec3(200.)), 1. - tr);
}`;

export const dropVert = /* glsl */`
precision highp float; in vec3 position; in vec4 aSeed; uniform mat4 viewMatrix, projectionMatrix; uniform vec3 cameraPosition, uBlock; uniform float uTime, uFall, uCamX, uTopDrop, uFloor, uBayAt; uniform vec4 uSlide; out vec2 vUv; out float vA;      // uSlide: crank radius, rod length, turning speed, crank angle here; uBlock: lower edge of the crosshead block at top centre, half width, front face
void main(){ vec3 c, u = vec3(0., 1., 0.); float len, w, on = 1.;
  if (aSeed.w < .30) { float h = uTopDrop - uFloor, sp = 2.6 + aSeed.w * 6.; c = vec3(uCamX + (aSeed.x - .5) * 3.4, uTopDrop - mod(aSeed.y * h + uFall * sp, h), (aSeed.z - .5) * 2.7); len = .03 + .15 * aSeed.w; w = .0022 + .0016 * aSeed.x; }      // loose rain
  else {      // oil that leaves the block: while it brakes toward the bottom it lets go of the lower edge, while it brakes toward the top it goes up from the upper one
    bool up = aSeed.y > .72; float f = up ? mix(4.75, 6.1, (aSeed.y - .72) / .28) : mix(1.75, 3.05, aSeed.y / .72), t = mod(uSlide.w - f, 6.28319) / max(uSlide.z, .1), k = uSlide.x / uSlide.y, q = k * sin(f), s = uSlide.x * (1. - cos(f)) + uSlide.y * (1. - sqrt(1. - q * q)), v = -uSlide.x * uSlide.z * (sin(f) + .5 * k * sin(2. * f)) * (.82 + .18 * aSeed.z);
    float rib = (floor(aSeed.x * 19.) + .5) / 19. * 2. - 1.; vec3 vel = vec3(rib * .5 + (fract(aSeed.x * 97.) - .5) * .25, v - 9.81 * t, .10 + .9 * fract(aSeed.z * 13.) * fract(aSeed.z * 7.)); c = vec3(uBayAt + rib * uBlock.y + (fract(aSeed.x * 53.) - .5) * .02, uBlock.x + (up ? .696 : 0.) - s + v * t - 4.905 * t * t, uBlock.z + .004) + vec3(vel.x, 0., vel.z) * t;
    u = normalize(vel); len = .007 + abs(vel.y) * .0022 * (.4 + aSeed.w); w = .0016 + .0034 * aSeed.w * aSeed.w; on = step(uFloor, c.y) * step(c.y, uTopDrop) * step(t, .42) * (uSlide.z > .1 ? 1. : 0.); }
  vec3 toC = cameraPosition - c; vec3 r = normalize(cross(u, toC)); float d = length(toC); vec3 p = c + r * position.x * max(w, d * .0006) + u * position.y * len; vUv = position.xy; vA = smoothstep(.25, .6, d) * (.35 + .65 * aSeed.w) * on * min(1., w / (d * .0006)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); if (on < .5) gl_Position = vec4(2., 2., 2., 1.); }`;
export const dropFrag = /* glsl */`
precision highp float; in vec2 vUv; in float vA; out vec4 frag; void main(){ float a = (1. - vUv.x * vUv.x) * (1. - vUv.y * vUv.y); frag = vec4(vec3(1., .70, .36) * (.4 + .6 * a * a) * (a * vA * .55), 0.); }`;

// The light grid of this instant: the hall's own light, what each burning cylinder throws, and the caged lamps of the closed crankcase, summed into one flat picture (depth slices side by side, six directions one above the other).
export const gridVert = 'precision highp float; in vec3 position; void main(){ gl_Position = vec4(position.xy, 0., 1.); }';
export const gridFrag = /* glsl */`
${head}
out vec4 frag; uniform sampler3D uVol, uVolF, uVolI; uniform vec3 uVolLo, uVolHi, uVolN, uVolFLo, uVolFHi, uVolFN, uVolILo, uVolIHi, uVolIN; uniform float uOpen, uShut, uVolOn, uTopDrop, uDeep; uniform float uNear; uniform vec4 uGasC[${MAXBAY}], uGlow[${MAXBAY}], uBay[${MAXBAY}], uLampK[${MAXBAY}], uVolK; uniform int uBays;
vec3 at(vec3 q, vec3 n, float f){ q = clamp(q, 0., 1.) * (n - 1.) + .5; return vec3(q.xy / n.xy, (q.z + f * n.z) / (n.z * 6.)); }
void main(){ ivec2 t = ivec2(gl_FragCoord.xy), n = ivec2(uVolN.xy); int f = t.y / n.y, z = t.x / n.x; vec3 p = mix(uVolLo, uVolHi, vec3(vec2(t - ivec2(z, f) * n), float(z)) / (uVolN - 1.)), M = vec3(0.);
  if (uVolOn > .5) { vec3 v = texelFetch(uVol, ivec3(t - ivec2(z, f) * n, f * int(uVolN.z) + z), 0).rgb; M = v * v * uVolK.x * uOpen; } else M = vec3(.06, .055, .05) * uOpen * (f == 3 ? .4 : f == 5 ? .3 : 1.) * smoothstep(-2.5, 0., p.z);
  float near = 1e9; int k = 0;
  for (int b = 0; b < uBays; b++) { float dx = p.x - uBay[b].x; if (abs(dx) < near) { near = abs(dx); k = b; } vec3 c = mix(uGasC[b].rgb * .2, uGlow[b].rgb, uNear) * uOpen; if (max(c.r, c.g) < .003 || abs(dx) > uVolFHi.x) continue; float v = texture(uVolF, at((vec3(dx, p.yz) - uVolFLo) / (uVolFHi - uVolFLo), uVolFN, float(f))).r, e = smoothstep(uVolFHi.x, uVolFHi.x * .7, abs(dx)); M += c * (v * v * uVolK.y * e); }
  if (p.y < uTopDrop && uOpen < 1.) { vec3 v = texture(uVolI, at((vec3(p.x - uBay[k].x, p.yz) - uVolILo) / (uVolIHi - uVolILo), uVolIN, float(f))).rgb; M += v * v * uVolK.z * (1. - uOpen) * uLampK[k].x / 60.; }
  M += vec3(1., .52, .16) * (uDeep * .16 * smoothstep(1.2, -2.2, p.y) * (f == 3 ? 1. : f == 2 ? .15 : .45) * max(0., 1. - near));      // the wet oil pan throws the low lamp back up on the webs
  frag = vec4(M, 1.); }`;
