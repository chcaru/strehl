"""The review's figures again, by size and by window: python -B first.py <window> ...
Rows: the whole render's merge (kept in the window), its finished master, and the controls."""
from common import *
import types

for name in sys.argv[1:]:
    w = window(name); c = Cells(w); s = shots(name); bend = J._steady(w)
    a, b = (np.array(s[k]) for k in ('a', 'b'))
    real = s['real']
    whole = w.whole
    S = J._photograph(WHOLE / WINDOWS[name][1] / 'master.tiff')
    pair = types.SimpleNamespace(names=['a', 'b'], base=types.SimpleNamespace(S=S), masters=(S,))
    m = J._matrix([w], pair); back = np.linalg.inv(m.astype(float)).astype(np.float32)
    x0, y0 = w.where(0, 0); h, wide = w.shape
    master = (np.array(np.rot90(J.ph.opened(S.master), S.turn)[y0:y0 + h, x0:x0 + wide], np.float32) @ back)[..., 1]
    np.save(G / 'out' / f'master-{name}.npy', master)
    r = np.random.default_rng(3); z = r.standard_normal(a.shape).astype(np.float32); z = blur(z, .35); z /= z.std()
    arms = {'flat, no drawing': np.full_like(a, a.mean()), 'flat, grain of a whole shot': a.mean() + z, 'merge, whole render': bend(whole[..., 1]), 'master': bend(master),
            'the mean of the two shots': (a + b) / 2, 'first shot alone': a,
            'mean blurred 0.4': blur((a + b) / 2, .4), 'mean blurred 0.7': blur((a + b) / 2, .7), 'mean blurred 1.0': blur((a + b) / 2, 1.),
            'master blurred 0.7': blur(bend(master), .7), 'master + grain of half a shot': bend(master) + .5 * z, 'master + grain of a whole shot': bend(master) + z,
            'the next cell to the right': np.roll(bend(master), -CELL, 1), 'shots before and behind': (np.array(s['before']) + np.array(s['behind'])) / 2}
    print(f'\n## {name}: {int(real.sum())} real cells, {int((real & s["inside"]).sum())} of them {EDGE} px inside; shared drawing at the middle cell, noises^2:',
          {n: round(float(np.median(c.mean(bands(a)[n] * bands(b)[n])[real])), 2) for n in SIZES})
    print(f'{"":<32}' + ''.join(f'{n:>26}' for n in SIZES) + '     (middle cell, all together, goes with no shot)')
    for arm, v in arms.items():
        t = strength(v, a, b, c)
        print(f'{arm:<32}' + ''.join('%10.2f %6.2f %8.2f' % kept(t, real, n) for n in SIZES), flush=True)
