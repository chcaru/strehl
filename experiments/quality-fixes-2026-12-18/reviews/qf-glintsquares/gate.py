"""The glint layer's gate of 2026-12-08 on the green scarab: writes the config, for anchor.py. python gate.py <out cfg> name=master ..."""
import json, sys, re
from rl import S
t = json.load(open(S.parent / 'wt/qf-review-glintsquares/experiments/round-2026-12-08/rims/results/s1-tiles-wide.json'))
fr = {re.search(r'f(\d+)', p.name[8:]).group(1): str(p) for p in (S / 'work').glob('green-s1-f*.npy')}
tiles = [x for x in t['tiles'] if str(x[2]) in fr and 127 <= x[2] <= 138]
json.dump({'white_log': str(S / 'runs/gs-layeroff/render.log'), 'dump': str(S / 'work/s1-glint'),
           'arms': dict(a.split('=', 1) for a in sys.argv[2:]), 'frames': fr, 'tiles': tiles, 'T': t['T'], 'probe': []}, open(sys.argv[1], 'w'), indent=1)
print(len(tiles), 'tiles', sorted(fr, key=int))
