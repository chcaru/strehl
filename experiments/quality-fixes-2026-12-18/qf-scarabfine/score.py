"""How strongly each kept arm draws what the two sharp shots share: python -B score.py <window> [arm files ...]
Cells 512 px inside every cut, without the rims of blurred light. 'free': cells where the glint layer changes nothing; 'glints': where it changes a tenth of the px or more."""
from common import *

name = sys.argv[1]
w = window(name); c = Cells(w); s = shots(name); bend = J._steady(w)
a, b = (np.array(s[k]) for k in ('a', 'b'))
files = sys.argv[2:] or sorted(p.name[len(f'arm-{name}-'):-4] for p in (G / 'out').glob(f'arm-{name}-*.npy') if not p.stem.endswith('rgb'))
load = lambda f: bend(np.load(G / 'out' / f'arm-{name}-{f}.npy'))
with_, without = load('p-no-restoration'), load('p-neither')
touched = c.mean((np.abs(with_ - without) > .05).astype(np.float32))
th, q = s['through'], s['pair']; i, j = np.indices(q.shape)
side = lambda d: np.where((q + d >= 0) & (q + d < len(th)), th[np.clip(q + d, 0, len(th) - 1), i, j], 0) / np.maximum(s['best'], 1e-9)
use = s['real'] & (np.maximum(side(-10), side(10)) < .25)                        # as 'drawing': without the rims of blurred light
use = use & s['inside'] & np.isfinite(c.mean(with_))
groups = {'all': use, 'free': use & (touched == 0), 'glints': use & (touched > .1)}
np.savez(G / 'out' / f'groups-{name}.npz', touched=touched, **groups)
print(f'## {name}. Cells: ' + ', '.join(f'{k} {int(v.sum())}' for k, v in groups.items()) + '. Middle cell, and all together (sum over sum)')
sizes = ('under 1', '1 to 2', '2 to 4', 'review')
print(f'{"":<28}' + ''.join(f'{g + " " + n:>17}' for g in groups for n in sizes))
rows = {}
for f in files:
    t = strength(np.nan_to_num(load(f)), a, b, c)
    row = [kept(t, m, n)[:2] for m in groups.values() for n in sizes]
    alone = kept(t, use, '1 to 2')[2]
    rows[f] = {n: t[n]['mine'] / np.maximum(t[n]['both'], 1e-9) for n in sizes}
    print(f'{f:<28}' + ''.join(f'{x:>11.2f} {y:.2f}' for x, y in row) + f'   alone {alone:.2f}', flush=True)
np.savez(G / 'out' / f'scores-{name}.npz', **{f'{f}|{n}': v for f, r in rows.items() for n, v in r.items()})
