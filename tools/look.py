#!/usr/bin/env python3
"""Photograph the page the way a stranger meets it: phone and large screen at 1, 3 and 6 seconds, then the main act.
  tools/look.py [OUTDIR] [--only phone|large] [--page page/index.html] [--act 'name|wait ms|javascript' ...]
Needs playwright and a chromium on the PATH. Prints page errors, any network request, and how long each picture took."""
import argparse, shutil, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parent.parent
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument('out', nargs='?', default='look'); a.add_argument('--only'); a.add_argument('--page', default=str(root / 'page/index.html')); a.add_argument('--act', action='append'); a.add_argument('--gpu', action='store_true', help='use the real GPU instead of software WebGL')
a = a.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); page = Path(a.page).resolve()
acts = a.act or ['crosshead|3500|window.__engine.goto(4,6)', 'crank|3500|window.__engine.goto(5,6)']
args = ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] + ([] if a.gpu else ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
bad = 0
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'), args=args)
    for name, w, h, phone in (('phone', 390, 844, True), ('large', 1440, 900, False)):
        if a.only and a.only != name: continue
        c = b.new_context(viewport={'width': w, 'height': h}, has_touch=phone, is_mobile=phone, device_scale_factor=1, offline=True); t = c.new_page(); t.set_default_timeout(60000)
        def err(e, n=name):
            global bad; bad += 1; print(n, 'ERROR', str(e)[:300], flush=True)
        t.on('pageerror', err); t.on('request', lambda r, n=name: r.url.startswith('http') and err('NETWORK ' + r.url))
        t0 = time.time(); t.goto(page.as_uri(), wait_until='commit')
        def snap(tag):
            s = time.time(); t.screenshot(path=out / f'{name}-{tag}.png'); print(f'{name} {tag}: asked at {s - t0:.1f} s, taken in {time.time() - s:.1f} s', flush=True)
        for s in (1, 3, 6): t.wait_for_timeout(max(0, 1000 * (s - time.time() + t0))); snap(f'{s}s')
        for x in acts:
            n, ms, js = (x.split('|', 2) + ['', ''])[:3]
            if js:
                try:
                    r = t.evaluate(js)
                    if isinstance(r, (str, int, float)): print(f'  {n}: {str(r)[:300]}')
                except Exception as e: err(e)
            t.wait_for_timeout(int(ms or 0)); snap(n)
        c.close()
    b.close()
try:
    from PIL import Image
    for name in ('phone', 'large'):
        f = sorted(out.glob(f'{name}-*.png'), key=lambda p: p.stat().st_mtime)
        if not f: continue
        ims = [Image.open(p).convert('RGB') for p in f]; cols = min(len(ims), 6 if name == 'phone' else 3); W, H = ims[0].size; k = min(1, 2000 / (W * cols)); W2, H2 = int(W * k), int(H * k)
        s = Image.new('RGB', (W2 * cols, H2 * -(-len(ims) // cols)))
        for i, im in enumerate(ims): s.paste(im.resize((W2, H2)), ((i % cols) * W2, (i // cols) * H2))
        s.save(out / f'sheet-{name}.jpg', quality=88); print('sheet', out / f'sheet-{name}.jpg')
except ImportError: pass
print(f'{page.stat().st_size / 2**20:.2f} MB, {bad} errors'); sys.exit(bool(bad))
