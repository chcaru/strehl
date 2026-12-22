"""Commission the viewer: plants at secret random places in a private copy (copy-on-write) of the decoded export, through the same sheet().

    python plant.py make  <seed>      writes work/plant-<seed>-*.png and the key work/plant-<seed>.json (not printed)
    python plant.py check <seed>      prints the key and what the PNG holds at each plant, turned back into nits

Plants: three one-pixel dots, a 24 px colour patch (the pixels' own light, hue turned: red and blue exchanged) and a 1 % step across a
flat 120 px square of 50 nits; on an animal sheet (tile rows 6 and 7, columns 12 and 13) and, for the ground view, a dot of 0.02 nits.
"""
import json
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

mode, seed = sys.argv[1], int(sys.argv[2])
P = V.W / 'work'
HDR = 'C:/strehl-scratch/impl/qf-javanicafinish/work/p1-HDR.npy'      # the finish lane's decode; tile.py compares it with this lane's own
R, C, GR, GC = 6, 12, 14, 18
if mode == 'make':
    g = np.random.default_rng(seed)
    a = np.load(HDR, mmap_mode='c')
    key = []
    put = lambda s: (int(g.integers(C * 400 + 30, C * 400 + 800 - s - 30)), int(g.integers(R * 400 + 30, R * 400 + 800 - s - 30)))  # noqa: E731
    x, y = put(120)
    a[y:y + 120, x:x + 60] = 50.
    a[y:y + 120, x + 60:x + 120] = 50.5
    key.append(dict(kind='step 1 %', x=x, y=y, size=120, nits=[50, 50.5]))
    x, y = put(24)
    a[y:y + 24, x:x + 24] = a[y:y + 24, x:x + 24][..., ::-1].copy()
    key.append(dict(kind='colour patch', x=x, y=y, size=24))
    for n in (3., 20., 200.):
        x, y = put(1)
        a[y, x] = n
        key.append(dict(kind='dot', x=x, y=y, nits=n))
    V.save(V.sheet(a, R, C, (1, 8)), P / ('plant-%d-animal.png' % seed))
    x, y = int(g.integers(GC * 400 + 20, GC * 400 + 780)), int(g.integers(GR * 400 + 20, GR * 400 + 700))
    a[y, x] = .02
    key.append(dict(kind='ground dot', x=x, y=y, nits=.02))
    V.save(V.sheet(a, GR, GC, (64,)), P / ('plant-%d-ground.png' % seed))
    json.dump(key, open(P / ('plant-%d.json' % seed), 'w'))
else:
    inv = np.linspace(0, 1000, 400001)
    code = V.show(np.repeat(inv[:, None], 3, 1).astype(np.float32))[:, 1].astype(int)

    def nits(c, gain):
        k = np.flatnonzero(code == c)
        return (inv[k[0]] / gain, inv[k[-1]] / gain) if len(k) else None
    im = np.array(Image.open(P / ('plant-%d-animal.png' % seed))).astype(int)
    gm = np.array(Image.open(P / ('plant-%d-ground.png' % seed))).astype(int)

    def at(x, y, r, c, off=0):
        x, y = x - c * 400, y - r * 400
        return y + 4 * (y >= 400), x + 4 * (x >= 400) + off
    o = np.load(HDR, mmap_mode='r')
    for k in json.load(open(P / ('plant-%d.json' % seed))):
        print(k)
        if k['kind'] == 'dot':
            for off, gain in ((0, 1), (816, 8)):
                p = im[at(k['x'], k['y'], R, C, off)]
                print('   x%d reads' % gain, p, 'light between %.2f and %.2f nits' % nits(p[1], gain))
        elif k['kind'] == 'ground dot':
            p = gm[at(k['x'], k['y'], GR, GC)]
            print('   x64 reads', p, 'light between %.4f and %.4f nits' % nits(p[1], 64))
        elif k['kind'].startswith('step'):
            l, r = im[at(k['x'] + 20, k['y'] + 3, R, C)], im[at(k['x'] + 100, k['y'] + 3, R, C)]
            print('   codes', l, r, nits(l[1], 1), nits(r[1], 1))
        else:
            q = np.array(o[k['y'] + 12, k['x'] + 12])
            print('   before', V.show(q[None, None])[0, 0], 'planted reads', im[at(k['x'] + 12, k['y'] + 12, R, C)], 'expected', V.show(q[::-1][None, None])[0, 0])
