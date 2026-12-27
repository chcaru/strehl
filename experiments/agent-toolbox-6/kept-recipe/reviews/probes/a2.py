"""The same miss, seen through the chosen look A2 and not Strehl's plain settings: python -B a2.py. The outline is set to "all animal"; the level map is of the cut."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import os, pathlib, shutil
import numpy as np, tifffile
G = pathlib.Path('G:/strehl-work/tb-review-kept-recipe/probe'); A = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-kept-recipe/finishes/green-scarab-a2')
W = G / 'a2work'; shutil.rmtree(W, ignore_errors=True); W.mkdir(); os.environ['REMAKE_WORK'] = str(W)
sys.path.insert(1, str(A))
turn = lambda v: np.ascontiguousarray(np.rot90(v, 1))
cure, trial, coded = (tifffile.imread(G / f'{n}.tiff') for n in ('cure', 'trial', 'coded-both')); m = turn(np.load(G / 'mask.npy')) > 0
np.save(W / 'up.npy', turn(trial)); np.save(W / 'alpha.npy', np.full((2048, 2048), 255, np.uint8))
import finals
from light import Master
p = finals.A
def pic(v):
    np.save(W / 'v.npy', turn(v)); M = Master(light='v.npy'); return np.concatenate([M.window(y, y + 256, 0, 2048, p) for y in range(0, 2048, 256)]) * 65535 + .5
a = pic(trial).astype(np.uint16).astype(np.int32)
for n, v in (('the layer as the file holds it', coded), ('no layer: the pit cure', cure)):
    b = pic(v).astype(np.uint16).astype(np.int32); d = np.abs(a - b).max(2); e = np.abs(np.rint(a / 257) - np.rint(b / 257)).max(2)
    print(f'{n}: under the mask most {d[m].max()}, 99 % {np.quantile(d[m], .99):.0f}, px over 16: {int((d[m] > 16).sum())} of {int(m.sum())}; outside most {d[~m].max()}; as 8 bits px {int((e[m] > 0).sum())}, most {int(e.max())}')
# the look frozen: A2's picture of the cut as one layer after the curve (mine.py's writer), to be laid on two different merges by run4.sh
import hashlib, json
sys.path.insert(1, 'C:/strehl-scratch/impl/wt/tb-review-kept-recipe/scripts')
from bench.history import _write_layer
f = G / 'frozen'; shutil.rmtree(f, ignore_errors=True); (f / 'data').mkdir(parents=True)
flat = np.ascontiguousarray(np.rot90(a, -1)).astype(np.float32) / 65535; np.save(G / 'a2.npy', np.ascontiguousarray(np.rot90(a, -1)))
_write_layer(f / 'part', flat, np.ones((2048, 2048), np.float32), (0, 0), (2048, 2048), 0, 'after'); of = hashlib.sha256((f / 'part').read_bytes()).hexdigest(); (f / 'part').rename(f / 'data' / of)
(f / 'settings.json').write_text(json.dumps({'version': 2, 'layers': [{'id': '1', 'name': 'the look, frozen', 'sha256': of, 'curve': 'after', 'strength': 1.0, 'marks': ['frozen']}]}), 'utf-8')
b = pic(coded).astype(np.uint16).astype(np.int32); d = np.abs(a - b).max(2); y, x = np.unravel_index(d.argmax(), d.shape); y, x = (int(np.clip(v - 75, 0, 1898)) for v in (y, x)); q = np.s_[y:y + 150, x:x + 150]
c = pic(cure); from PIL import Image
row = np.concatenate([np.rint(v[q] / 257.).astype(np.uint8) for v in (c, a, b)] + [np.repeat(np.minimum(d[q], 255)[..., None], 3, 2).astype(np.uint8)], 1)
Image.fromarray(row).resize((1200, 300), Image.NEAREST).save(G / 'a2-worst.png'); print('worst place, crop at', y, x, 'upright')
