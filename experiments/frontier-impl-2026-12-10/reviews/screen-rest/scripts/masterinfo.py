"""Review: what the D3 proxy's master hue rests on. Prints the master's description and recipe, and in the
lane's harlequin, moth and scarab D3 crops the share of master pixels with a negative channel (the lane's
OKLab conversion clips those to zero before taking the hue)."""
import json
import pathlib
import sys

import numpy as np
import tifffile

SCR = pathlib.Path('C:/strehl-scratch/impl/review-screen')
LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
PICS = {'harl': ('strehl-1795373067952-16708-0', 6800, 3000), 'moth': ('strehl-1796662060204-26336-0', 1600, 1400),
        'scarab': ('strehl-1796501579584-8236-0', 6400, 3000)}
for tag, (d, x, y) in PICS.items():
    with tifffile.TiffFile(str(LIB / d / 'master.tiff')) as t:
        desc = t.pages[0].description
        m = t.pages[0].asarray(out='memmap')
    print('==', tag, m.shape, m.dtype)
    print(desc[:1500])
    c = np.asarray(m[y:y + 400, x:x + 400], np.float64)
    lum = c @ np.array([0.2126, 0.7152, 0.0722])
    lit = lum > np.percentile(lum, 50)
    neg = (c < 0).any(-1)
    print('crop: negative channel in %.1f %% of pixels, %.1f %% of the brighter half; min per channel %s' % (
        100 * neg.mean(), 100 * neg[lit].mean(), np.round(c.min((0, 1)), 4)))
    # how negative relative to the largest channel
    rel = c.min(-1) / np.maximum(c.max(-1), 1e-9)
    print('min channel / max channel, brighter half: p5 %.3f p50 %.3f' % tuple(np.percentile(rel[lit], [5, 50])))
    r = json.loads((SCR / 'dev' / tag / 'recipe.json').read_text())
    print(json.dumps(r)[:1200])
