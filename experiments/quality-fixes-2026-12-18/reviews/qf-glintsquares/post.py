"""Keep of a single-frame master only what the comparisons read: 64 px colour crops at the places, and green for the gate."""
import json, sys
import numpy as np
from rl import LANE, S, master
def keep(tag):
    pic = {'n11': 'n11', 's1': 'gs'}[tag.split('-')[0]]
    m = master(S / 'runs' / tag / 'master.tiff')
    P = [(d['x'], d['y']) for d in json.load(open(LANE / 'counts' / {'n11': 'n11-c22.json', 'gs': 'gs.json'}[pic]))['list'] + json.load(open(S / 'work' / ('sample-%s.json' % pic)))]
    np.save(S / 'work' / ('crops-%s.npy' % tag), np.stack([np.asarray(m[y - 32:y + 32, x - 32:x + 32]) if 32 <= y < m.shape[0] - 32 and 32 <= x < m.shape[1] - 32 else np.zeros((64, 64, 3), np.float32) for x, y in P]))
    if tag.startswith('s1'):
        np.save(S / 'work' / ('green-%s.npy' % tag), np.clip(np.asarray(m[..., 1]), -60000, 60000).astype(np.float16))
