"""dense_page.py PAGE_FOLDER OUT.html : the dense machine and its viewer as one file that opens without a server.
Takes PAGE_FOLDER/src/machine/*.js and PAGE_FOLDER/assets/machine.bin, packs the machine as base64 and the modules through an import map."""
import base64, re, sys
from pathlib import Path
P, out = Path(sys.argv[1]), Path(sys.argv[2]); b64 = lambda b: base64.b64encode(b).decode()
mods = {}
for n in ('index', 'gl', 'read', 'motion', 'shaders', 'codec'):
    t = (P / f'src/machine/{n}.js').read_text(); mods['m/' + n] = re.sub(r"from '\./(\w+)\.js'", r"from 'm/\1'", t)
imap = '{"imports":{' + ','.join(f'"{k}":"data:text/javascript;base64,{b64(v.encode())}"' for k, v in mods.items()) + '}}'
view = (P / 'dense-view.html').read_text()
assert '<!--MODULES-->' in view and '<!--MACHINE-->' in view
view = view.replace('<!--MODULES-->', f'<script type="importmap">{imap}</script>').replace('<!--MACHINE-->', f'<script type="application/octet-stream" id="machine">{b64((P / "assets/machine.bin").read_bytes())}</script>')
out.write_text(view); print(out, out.stat().st_size)
