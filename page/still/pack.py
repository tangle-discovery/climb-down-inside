#!/usr/bin/env python3
"""python3 page/still/pack.py DIR : the finished frames and films to page/assets, with their cameras.

DIR holds  state.json            what page/still/state.mjs gave the renderer
           wide-000.png, tall-000.png   frame 0 of each film after hold.py
           wide.json, tall.json         the cameras render.py wrote beside the frames
           film-wide.webm, film-tall.webm       from encode.sh
           front-wide.png, front-tall.png       the same instant, larger, for the repository's front page (optional)

poster-*.webp is frame 0 of the film, so the page can change from picture to film without a jump.
"""
import hashlib, io, json, math, re, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
D = Path(sys.argv[1]); HERE = Path(__file__).resolve().parent; OUT = HERE.parent / 'assets'; ROOT = HERE.parent.parent
FRAMES, STEP, FPS, BAY = 90, 4, 19, 1
def webp(im, path, limit):
    lo, hi, best = 30, 96, None
    while lo <= hi:
        q = (lo + hi) // 2; b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6)
        if b.tell() <= limit: best, lo = (q, b.getvalue()), q + 1
        else: hi = q - 1
    path.write_bytes(best[1]); back = np.asarray(Image.open(path).convert('RGB'), float); e = ((back - np.asarray(im, float)) ** 2).mean()
    print(path.relative_to(ROOT), im.size, 'quality', best[0], len(best[1]) // 1000, 'kB', 'PSNR %.1f dB' % (10 * math.log10(65025 / e)))
def seen(cam, p):
    """Where a point (page axes, metres) lies in the picture, 0..1 from the left and from the top."""
    e, t, p = (np.array(v, float) for v in (cam['position'], cam['target'], p)); f = t - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    d = p - e; k = math.tan(math.radians(cam['fov'] / 2)) * (d @ f); return [round(0.5 + d @ r / k / 2 * cam['size'][1] / cam['size'][0], 4), round(0.5 - d @ u / k / 2, 4)]
state = json.loads((D / 'state.json').read_text()); lay = json.loads((ROOT / 'cad/layout.json').read_text())
# the page's own fingerprint of the engine: sha1 of JSON.stringify(engine.geometry), see page/build.mjs
import subprocess
geom = subprocess.run(['node', '-e', "const e=JSON.parse(require('fs').readFileSync(process.argv[1]));process.stdout.write(require('crypto').createHash('sha1').update(JSON.stringify(e.geometry)).digest('hex').slice(0,12))", str(ROOT / 'engine.json')], capture_output=True, text=True, check=True).stdout
men = {k: [float(v) for v in m.split(',')] for k, m in re.findall(r"'slice-(wide|tall)'.*?man=\(([^)]*)\)", (HERE / 'render.py').read_text())}
crown = [lay['cylinder_x_m'][BAY - 1], lay['heights_m']['crown_rim_tdc'], 0]
poster = {'crank': state['crank'], 'bay': BAY, 'axes': 'page: x along the shaft, y up, z = -exhaust side; metres; fov vertical, degrees', 'how': 'poster-*.webp is frame 0 of film-*.webm; cylinder "bay" is sawn open, the others are closed; open = its piston crown at the top, 0..1 of the picture from the upper left'}
film = {'engine': geom}
for k in ('wide', 'tall'):
    im = Image.open(D / f'{k}-000.png').convert('RGB'); webp(im, OUT / f'poster-{k}.webp', 330e3); cam = json.loads((D / f'{k}.json').read_text()); cam['size'] = list(im.size)
    x, y, turn = men[k]; view = {'position': cam['position'], 'target': cam['target'], 'fov': cam['fov'], 'size': cam['size']}; view['open'] = seen(cam, crown); view['person'] = [x, -2.594, -y, turn]
    poster[k] = {'image': f'poster-{k}.webp', **view}; shutil.copyfile(D / f'film-{k}.webm', OUT / f'film-{k}.webm'); film[k] = {'file': f'film-{k}.webm', 'crank0': state['crank'], 'degPerFrame': STEP, 'frames': FRAMES, 'fps': FPS, 'bay': BAY, **view}
    if (D / f'front-{k}.png').exists(): webp(Image.open(D / f'front-{k}.png').convert('RGB'), HERE / f'front-{k}.webp', 490e3)
(OUT / 'poster.json').write_text(json.dumps(poster, indent=1)); (OUT / 'film.json').write_text(json.dumps(film, indent=1))
