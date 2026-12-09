"""Build a bt.py / local.py config from this lane's renders.

  python mkcfg.py <subject> <tiles.json | -> <out.json> <arm> [arm ...] [--W=64] [--iqr=1.0] [--peaks=0.75]

Arms are out/<subject>-<arm>/master.tiff (the first is the ref, whose depth map local.py reads);
planes are out/<subject>-p<k>/{green.tif | master.tiff}, every one that exists with exit 0.
With a tiles file (the audit's <subject>-tiles.json) the tiles and ground are taken from it (bt.py).
"""
import json
import pathlib
import sys

O = pathlib.Path('C:/strehl-scratch/sw/edges/out')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: float(a.split('=')[1]) for a in sys.argv[1:] if a.startswith('--')}
subj, tiles, out, arms = args[0], args[1], args[2], args[3:]


def ok(tag):
    s = O / tag / 'sha256.txt'
    return s.exists() and 'exit 0' in s.read_text()


masters = {a: str(O / f'{subj}-{a}' / 'master.tiff') for a in arms if ok(f'{subj}-{a}')}
frames = {}
for d in O.glob(f'{subj}-p*'):
    k = d.name[len(subj) + 2:]
    if k.isdigit() and ok(d.name):
        f = d / 'green.tif' if (d / 'green.tif').exists() else d / 'master.tiff'
        if f.exists():
            frames[k] = str(f)
cfg = {'ref': arms[0], 'masters': masters, 'frames': frames, 'frames_native': True,
       'depth': str(O / f'{subj}-{arms[0]}' / 'result.depth.tif')}
cfg.update({k: (int(v) if k == 'W' else v) for k, v in opt.items()})
if tiles != '-':
    tl = json.load(open(tiles))
    cfg.update({'T': tl['T'], 'pairs': tl['pairs'], 'tiles': tl['tiles'], 'ground': tl['ground']})
json.dump(cfg, open(out, 'w'), indent=1)
print('arms', list(masters), 'frames', len(frames), 'missing arms', [a for a in arms if a not in masters])
