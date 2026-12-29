"""Every judge of this lane is given its own reference: the sharpest shots themselves, in the place of the mends. It has to be with them, or to refuse.

    python -B itself.py beetle | one | two | three [last]          # last: only what `fallen` calls false, and why

`beetle` is the black jewel beetle, another finish than the green scarab's, whose three windows are the others. For the beetle the finished shots are those that a picture
lane made on the graphics card with its own script; for the scarab those of that lane before it. Read: kept windows and what the two lanes left. The window of the beetle was
filled by a build that ends in -dirty."""
import pathlib
import pickle
import sys
which, short, sys.argv[1:] = sys.argv[1], 'last' in sys.argv, ['N']
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from importlib import import_module                                             # noqa: E402
L = import_module('lines-3')
import numpy as np                                                              # noqa: E402
from bench import fallen, nearer, sharpest                                      # noqa: E402
from bench.points import WITNESS                                                # noqa: E402
TRIAL = pathlib.Path('G:/strehl-work/qf-mends2/trial-2')
if which == 'beetle':
    import tifffile
    w = L.window(L.KEPT / 'beetle').inner
    v = pickle.loads((TRIAL / 'fold-base.pkl').read_bytes())['light']
    places = [n[:3] for n in pickle.loads((TRIAL / 'fold-mended-2525988f.pkl').read_bytes())['near']]
    shot, _ = pickle.loads((TRIAL / 'shot-2525988f.pkl').read_bytes())          # steps of 255
    (x, y), (h, wide) = w.where(0, 0), w.shape
    old = np.array(
        tifffile.imread('G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff')[y:y + h, x:x + wide])
    new = np.uint16(np.clip(shot * 257 + .5, 0, 65535))
else:
    w, v = L.window(L.KEPT / L.WINDOWS[which]).inner, L.merge(which)
    r = {(q['x'], q['y']): q['r'] for q in L.rows(which)}
    places = [(*at, r[at]) for name, at in L.kept() if name == which]
    (x, y), (h, wide) = w.where(0, 0), w.shape
    old, new = (np.array(L.finished(n)[y + L.Y:y + L.Y + h, x:x + wide]) for n in ('newer', 'shots-whole'))
corner = w.where(0, 0)
s = sharpest(w, at=places, into=v)
print(which, s, flush=True)
moved = np.abs(old.astype(np.int32) - new).max(2) > 257
print(f'the finished pictures differ by over a step at {moved.sum():,} px, {(moved & (s.laid == 0)).sum():,} of them outside the shots')


def tell(what, found):
    print(f'{which}, {what}:', found if isinstance(found, str) else found.count | {'controls': found.controls, 'blind': found.blind} if hasattr(found, 'count') else found.counts, flush=True)
    return found


if not short:
  try:
    tell('nearer, two finished pictures and nothing else', nearer(old, new, places, shots=w, corner=corner))
  except ValueError as why:
    tell('nearer, two finished pictures and nothing else', f'REFUSED: {why}')
  tell('nearer, two finished pictures and the finished shot', nearer(old, new, places, shots=w, sharp=new, corner=corner))
  tell('nearer, the two merges', nearer(v, s, places, shots=w))
  tell('fallen, two finished pictures and nothing else', fallen(old, new, shots=w, corner=corner))
f = tell('fallen, with the two merges under them', fallen(old, new, shots=w, merges=(v, s), corner=corner))
# what is called false though the shot itself shows it: is the plane of that shot sharp there at all? If not, it is the blur that this shot has of another depth, and false is right
own = np.full(w.shape, -1)
depth = np.full(w.shape, np.inf)
for (px, py, pr, plane) in s.places:
    i, j = np.ogrid[:h, :wide]
    d = np.hypot(i + y - py, j + x - px) - pr
    m = (d < depth) & (d < 40)
    own[m] = w.numbers.index(plane)
    depth = np.minimum(d, depth)
bad = [p for p in f.against if p.says == 'added and is false']
if bad:
    from bench.sharpest import bands
    from bench import points
    e, times, high = points.HALF, np.zeros((len(bad), len(w.numbers))), np.zeros((len(bad), len(w.numbers)))
    for k in range(len(w.numbers)):
        light, spread = w._both(k)
        for n, p in enumerate(bad):
            i, j, c = p.y - y, p.x - x, points.COLOURS.index(p.colour)
            q = points.root(points.patch(light[..., c], i, j))
            high[n, k] = points.height(q[..., None])[e - 1:e + 2, e - 1:e + 2].max()
            times[n, k] = bands(q, max(float(spread[i, j]), 0) / (4 * q[e, e] ** 2))[0][e, e]
    mine = np.array([own[p.y - y, p.x - x] for p in bad])
    beside = np.array([(high[n, max(k - 1, 0)] + high[n, min(k + 1, high.shape[1] - 1)]) / 2 / max(high[n, k], 1e-6) for n, k in enumerate(mine)])
    whole = np.array([(own[max(p.y - y - 6, 0):p.y - y + 7, max(p.x - x - 6, 0):p.x - x + 7] == k).all() for p, k in zip(bad, mine)])
    share = np.array([times[n, own[p.y - y, p.x - x]] / times[n].max() for n, p in enumerate(bad)])
    grain, seam = (share >= WITNESS) & (beside < .5), (share >= WITNESS) & (beside >= .5) & ~whole
    print(f'{which}: of the others {grain.sum()} stand under half as high in the shots before and after it: grain of this one shot. {seam.sum()} more have the seam to another shot within 6 px. '
          'What is left:', [(p.x, p.y, p.colour, round(float(q), 2), round(float(b), 2)) for p, q, b, g, s in zip(bad, share, beside, grain, seam) if q >= WITNESS and not g and not s])
    print(f'{which}: of {len(bad)} that are called false, the shot that shows them has under {WITNESS:.0%} of the drawing of the sharpest plane there at {(share < WITNESS).sum()}; the others:',
          [(p.x, p.y, p.colour, round(float(q), 2)) for p, q in zip(bad, share) if q >= WITNESS][:12])
    f.save(L.OUT / f'itself-{which}-{L.os.getpid()}.png')
