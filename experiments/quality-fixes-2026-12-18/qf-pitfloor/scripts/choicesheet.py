"""The forms at the shown places, native px and four times, one transform a row.    python -B choicesheet.py <out folder>      (light; after choice.py)

Columns: today, the haze rule, that rule from scale 1 with the range at every scale, the same with the foreign-light rule, and one captured plane at the grain's own focus.
Green, shown as sqrt of light over the 99 % point of the captured plane's crop. Replay; no render confirms it."""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

import fold

ARMS = ('today', 'rule cf', 'cf 1, sure', 'all, foreign .1')
out = pathlib.Path(sys.argv[1])
for tag in ('cyA', 'cyB', 'beP', 'beF'):
    f = 'G:/strehl-work/qf-pitfloor/stage/choice-%s-three.npz' % tag
    if not pathlib.Path(f).exists():
        continue
    fold.CUT.clear()
    z, S, p = np.load(f), fold.opened(tag), json.load(open('G:/strehl-work/qf-pitfloor/stage/%s-depth.json' % tag))
    v = {n: z[n] for n in ARMS}
    dy, dx = (256, 2048) if tag == 'beF' else (0, 0)
    rows = []
    for q, (y, x) in p['here'].items():
        y, x = y + dy, x + dx
        c = np.s_[y - 48:y + 48, x - 48:x + 48]
        a = fold.picture(S.raw(p['best'][q])[:12], 1)[c]
        top = np.percentile(a, 97)
        t = [np.rot90((255 * np.sqrt((u / top).clip(0, 1))).astype(np.uint8)) for u in [v[n][c] for n in ARMS] + [a]]
        rows.append(np.concatenate([np.pad(u, 1, constant_values=255) for u in t], 1))
    im = Image.fromarray(np.concatenate(rows))
    im.save(out / ('choice-%s-native.png' % tag))
    im.resize((im.width * 3, im.height * 3), 0).save(out / ('choice-%s-x3.png' % tag))
    print(tag, 'rows', list(p['here']))
