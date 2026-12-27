#!/usr/bin/env python3
"""python3 page/still/hold.py 'frames/wide-*.png' OUTDIR

Holds still what stands still. The camera never moves and most of the engine is closed, but the denoiser leaves a
faint crawl of one or two steps in 255. Where a pixel never leaves its own median by more than QUIET over the whole
turn it is given that median in every frame; between QUIET and LOUD it is eased back to its own value.
Nothing that really changes (a lamp, a shadow, a reflection) stays under QUIET, and the film spends its bytes on it."""
import glob, os, sys
import numpy as np
from PIL import Image, ImageFilter
QUIET, LOUD = 3.0, 7.0
fs = sorted(glob.glob(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
F = np.stack([np.asarray(Image.open(f).convert('RGB')) for f in fs])
H = F.shape[1]; mid = np.empty(F.shape[1:], np.uint8); dev = np.empty(F.shape[1:3], np.float32)
for y in range(0, H, 64):
    b = F[:, y:y + 64]; m = np.median(b, 0); mid[y:y + 64] = np.round(m)
    dev[y:y + 64] = np.abs(b.astype(np.float32) - m).max((0, 3))       # the largest step in any frame: a falling drop crosses a pixel once and must stay
dev = np.asarray(Image.fromarray(np.clip(dev * 16, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 16       # two pixels wider, soft
w = np.clip((dev - QUIET) / (LOUD - QUIET), 0, 1)[..., None]
for f, a in zip(fs, F): Image.fromarray(np.round(mid + (a.astype(np.float32) - mid) * w).astype(np.uint8)).save(os.path.join(out, os.path.basename(f)), compress_level=1)
print(len(fs), 'frames; held still:', round(100 * float((w == 0).mean()), 1), '% of the picture; moving:', round(100 * float((w == 1).mean()), 1), '%')
