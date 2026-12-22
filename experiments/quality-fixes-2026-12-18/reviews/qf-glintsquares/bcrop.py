"""Finding B: default and knee off at the 8 places, own scale per place, blue channel after. python bcrop.py"""
import json
import numpy as np
from PIL import Image
from rl import LANE, S, master, up
L = json.load(open(LANE / 'counts/n11-svpf.json'))['list']; M = [master(S / ('runs/%s/master.tiff' % t)) for t in ('svpf-off', 'svpf-kneeoff')]
rows = []
for d in L:
    w = np.s_[d['y'] - 12:d['y'] + 12, d['x'] - 12:d['x'] + 12]; c = [np.asarray(m[w], np.float64) for m in M]
    e = lambda v, s: (np.clip(v / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    rows.append(np.concatenate([up(e(v, 1.2), 5) for v in c] + [up(np.repeat(e(v[..., 2:], 3.0), 3, -1), 5) for v in c], 1))
Image.fromarray(np.concatenate([np.concatenate(rows[:4], 0), np.concatenate(rows[4:], 0)], 1)).save(S / 'crops/findb.png')
