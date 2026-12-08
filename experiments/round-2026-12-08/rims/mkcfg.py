"""Write anchor.py's config for one subject.

  python mkcfg.py <scratch out dir> <subject prefix> <tiles.json> <out cfg> [arm ...]

Arms default to off, on, split4 (`<prefix>-<arm>/master.tiff`); the glint dump is the on arm's;
frames are every `<prefix>-f<k>/master.tiff` that exists for the tiles' frames and the probes.
"""
import json
import pathlib
import sys

out, pre, tiles_p, cfg_p = sys.argv[1:5]
arms = sys.argv[5:] or ['off', 'on', 'split4']
o = pathlib.Path(out)
t = json.load(open(tiles_p))
frames = {p.name[len(pre) + 2:]: str(p / 'master.tiff') for p in o.glob(f'{pre}-f*') if (p / 'master.tiff').exists()}
tiles = [x for x in t['tiles'] if str(x[2]) in frames]
cfg = {'white_log': str(o / f'{pre}-off' / 'log.txt'), 'dump': str(o / f'{pre}-on' / 'glint'),
       'arms': {a: str(o / f'{pre}-{a}' / 'master.tiff') for a in arms}, 'frames': frames,
       'tiles': tiles, 'T': t['T'], 'probe': [-6, -3, -1, 1, 3, 6]}
json.dump(cfg, open(cfg_p, 'w'), indent=1)
print(len(tiles), 'tiles of', len(t['tiles']), 'frames', sorted(frames, key=int))
