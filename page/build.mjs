#!/usr/bin/env node
// node page/build.mjs: one self-contained page/index.html from src, engine.json, the packed model, the cycle tables and the knowledge rows.
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { spawnSync } from 'node:child_process'; import zlib from 'node:zlib'; import { fileURLToPath } from 'node:url'; import { build } from 'esbuild'; import { tables } from './tables.mjs'; import { book } from './book.mjs'; import { createHash } from 'node:crypto';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, '..'), at = (...p) => path.join(here, ...p);
const read = (f, d) => fs.existsSync(f) ? fs.readFileSync(f) : d, json = (f, d) => { const b = read(f); return b ? JSON.parse(b) : d; };
const engine = json(path.join(root, 'engine.json')), layout = json(path.join(root, 'cad/layout.json'));
const lines = f => (read(f, Buffer.from('')).toString().split('\n').filter(l => l.trim()).map(l => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean));
const csv = f => { const t = read(f, Buffer.from('')).toString().trim(); if (!t) return []; const rows = t.split('\n').map(l => [...l.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map(m => (m[1] ?? m[2]).replaceAll('""', '"'))), h = rows.shift(); return rows.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]]))); };
const parts = csv(path.join(root, 'parts.csv')).map(({ id, name, material, mass_kg_per_copy, published_kg, provenance }) => ({ id, name, material, mass_kg_per_copy, published_kg, provenance }));
const data = { engine, parts, layout, cycles: await tables(), results: json(path.join(root, 'analysis/results.json'), {}), failures: json(path.join(root, 'analysis/failures.json'), []), frontier: lines(path.join(root, 'frontier.jsonl')), hang: json(at('src/hang.json'), []), sources: json(path.join(root, 'refs/sources.json'), {}), poster: json(at('assets/poster.json'), null) };
// where acid and water settle on the liner's wall: worked out for this engine alone, so another one goes without.
// The painter's pictures were made from this engine as well: a remixed one opens on itself. The baked light goes in for every engine: the print, the mirrors and the hall are kept, the grid through the engine is switched off in scene.js
const geom = createHash('sha1').update(JSON.stringify(engine.geometry)).digest('hex').slice(0, 12), own = csv(path.join(root, 'validation/results.csv')).some(r => r.engine === engine.name); if (data.poster?.engine ? data.poster.engine !== geom : !own) data.poster = null;
if (own) data.dew = json(path.join(root, 'analysis/liner.json'), {}).dew?.down;
// the painter's films, if they were made from this very engine
data.book = book(root, { engine, cycles: data.cycles });   // the test book's pages, read from the repository's files
const F = data.poster && json(at('assets/film.json'), null), films = {};
if (F) for (const k of ['wide', 'tall', 'bay7']) if (F[k]?.file && fs.existsSync(at('assets', F[k].file))) { if (F.engine && F.engine !== geom) { console.error(`film ${k}: made from another engine (${F.engine}, this is ${geom}), left out`); continue; } films[k] = F[k]; }
data.film = films;
// the still wakes by itself: cylinder 1's own fire, as strong as the computed burn makes it, before any of the engine is loaded
const PO = data.poster, burn = PO?.burn || { from: 0, step: 1, v: [0, 0] }, full = data.cycles.rows.find(r => r.load === 1 && r.cut === 0) || data.cycles.rows[0], rate = full.rpm * 6 / 200;
const pc = (a, b) => (a / b * 100).toFixed(3) + '%', crop = {}; for (const [k, n, d] of [['W', 'wide', '37% 42%'], ['T', 'tall', '37% 42%']]) crop[`/*O${k}*/`] = PO?.[n]?.open ? PO[n].open.map(v => pc(v, 1)).join(' ') : d; for (const [k, n] of [['W', 'wide'], ['T', 'tall']]) { const v = PO?.[n], c = v?.fire?.crop || [0, 0, 1, 1], [w, h] = v?.size || [1, 1]; Object.assign(crop, { [`/*F${k}L*/`]: pc(c[0], w), [`/*F${k}T*/`]: pc(c[1], h), [`/*F${k}W*/`]: pc(c[2] - c[0], w), [`/*F${k}H*/`]: pc(c[3] - c[1], h) }); }
const js = await build({ entryPoints: [at('src/main.js')], bundle: true, minify: true, format: 'iife', target: 'es2022', write: false, legalComments: 'none', loader: { '.css': 'text' } });
const pack = b => { const g = zlib.gzipSync(b, { level: 9 }); g[9] = 255; return g.toString('base64'); };   // ordinary gzip, so that anybody can see what is packed; byte 9 names the system, 255 says unknown
const bin = (id, b) => `<script type="application/octet-stream" id="${id}">${pack(b)}</script>`;
let html = fs.readFileSync(at('src/index.html'), 'utf8');
const font = f => read(at('fonts', f), Buffer.alloc(0)).toString('base64'), img = f => { const b = read(at('assets', f)); return b ? `data:image/webp;base64,${b.toString('base64')}` : ''; };
const css = (fs.readFileSync(at('src/style.css'), 'utf8') + read(at('src/book.css'), '')).replace(/url\(font:([\w.-]+)\)/g, (_, f) => `url(data:font/woff2;base64,${font(f)})`).replace(/url\(img:([\w.-]+)\)/g, (_, f) => data.poster && img(f) ? `url(${img(f)})` : 'none');
const put = (k, v) => { html = html.split(k).join(v); };
let css2 = css; for (const k in crop) css2 = css2.split(k).join(crop[k]); put('/*CSS*/', css2);
put('/*WAKE*/', `(()=>{let t0=performance.now();const w=${JSON.stringify(burn.v)},r=${rate.toFixed(3)},s=${PO?.crank ?? -1},f0=${burn.from},st=${burn.step},e=document.getElementById('fire'),deg=()=>${PO?.burn ? 's+(performance.now()-t0)/1000*r%80' : 's'};window.__wake={deg,again:()=>{t0=performance.now();f()}};const f=()=>{const d=deg(),x=Math.max(0,Math.min(w.length-1.001,(d-f0)/st)),i=x|0,v=w[i]+(w[i+1]-w[i])*(x-i);e.style.opacity=v*Math.min(1,(s+80-d)/9)*(.95+.05*Math.sin(d*11)*Math.sin(d*7.3));if(!document.body.classList.contains('live'))requestAnimationFrame(f)};f()})()`);
put('<!--DATA-->', bin('data', Buffer.from(JSON.stringify(data))) + bin('model', fs.readFileSync(at('assets/model.bin'))) + bin('light', fs.readFileSync(at('assets/light.bin'))) + Object.keys(films).map(k => `<script type="application/octet-stream" id="film-${k}">${fs.readFileSync(at('assets', films[k].file)).toString('base64')}</script>`).join(''));
put('/*JS*/', js.outputFiles[0].text.replace(/<\/script/g, '<\\/script'));
fs.writeFileSync(at('index.html'), html);
const mb = fs.statSync(at('index.html')).size / 2 ** 20; console.log(`page/index.html ${mb.toFixed(2)} MB`); if (mb > 7) { console.error('over 7 MB'); process.exit(1); }
