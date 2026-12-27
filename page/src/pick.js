// Touch a thing and a workshop tag comes up on a wire: what it is, one fact, and where the fact comes from.
import { surfaceVert } from './shaders.js';
const OWN = { 126: 'mate', 125: 'rail_unit', 124: 'thermo', 123: 'drain' };
export const MATE = 126;                                                 // his number, where the engine's own things carry their part
export function makePick(R, names) {
  const T = R.THREE, rt = new T.WebGLRenderTarget(1, 1), px = new Uint8Array(4), mats = {};
  const vert = surfaceVert.replace(/void main\s*\(\)\s*\{/, 'flat out float vPart; out vec3 vAt; void main(){ vPart = aNor.z * 127.;').replace(/\}\s*$/, ' vAt = vPos; }');
  const frag = 'precision highp float; precision highp int; flat in float vPart; flat in int vBay; in vec3 vAt; out vec4 o; uniform int uKind; uniform vec4 uCut; void main(){ if (uKind == 0 && vAt.z > (vAt.y < uCut.z ? uCut.x : uCut.y)) discard; o = vec4((vPart + .5) / 255., (float(vBay) + .5) / 255., gl_FrontFacing ? 0. : 1., 1.); }';
  const skip = /sign|lamps|hall|gallery|person|stand|grates|ladder|rail_sign|numbers|mate_deck|mark_chisel/;
  // the things made by the page itself get a number of their own
  const mark = () => { for (const [re, id] of [[/^rail_(unit|in|out)$/, 125], [/^mark_thermo/, 124], [/^mark_drain/, 123]]) for (const k in R.groups) if (re.test(k)) { const a = R.groups[k].mesh.geometry.attributes.aNor; if (a.array[2] !== id) { for (let i = 2; i < a.array.length; i += 4) a.array[i] = id; a.needsUpdate = true; } } };
  return (x, y) => { mark(); const cam = R.cam, W = innerWidth, H = innerHeight, back = [];
    for (const k in R.groups) { const m = R.groups[k].mesh; back.push([m, m.material, m.visible]); if (skip.test(k)) { m.visible = false; continue; } mats[k] ||= (() => { const c = m.material.clone(); c.uniforms = m.material.uniforms; c.vertexShader = vert; c.fragmentShader = frag; c.transparent = false; return c; })(); m.material = mats[k]; }
    const fx = [R.gas, R.glow, R.drops].filter(Boolean).map(m => [m, m.visible]); for (const [m] of fx) m.visible = false;
    cam.setViewOffset(W, H, x, y, 1, 1); cam.updateProjectionMatrix(); const col = R.gl.getClearColor(new T.Color()), al = R.gl.getClearAlpha(); R.gl.setClearColor(0xffffff, 1); R.gl.setRenderTarget(rt); R.gl.clear(); R.gl.render(R.scene, cam); R.gl.readRenderTargetPixels(rt, 0, 0, 1, 1, px); R.gl.setRenderTarget(null); R.gl.setClearColor(col, al); cam.clearViewOffset(); cam.updateProjectionMatrix();
    for (const [m, a, v] of back) { m.material = a; m.visible = v; } for (const [m, v] of fx) m.visible = v; if (px[1] > 200) return null; const id = OWN[px[0]] || names?.[px[0]]; return id ? { id, bay: px[1] } : null; };
}
