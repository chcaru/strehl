"""The lane's replay on the engine's own kept windows: today, haze rule, the per-level clamp, and the proposed form.    under under.py (card); after keep-engine.py
Uses the lane's fold.py as it is (read only). The scarab is a stack the form was never tried on. Writes keep/<window>-replay.npz (green, picture px)."""
import json
import sys
import numpy as np
sys.path[:0] = ['C:/strehl-scratch/impl/wt/qf-pitfloor/experiments/quality-fixes-2026-12-18/qf-pitfloor/scripts', 'C:/strehl-scratch/impl/wt/tb3-window/scripts']
import torch      # noqa: E402
import bench      # noqa: E402
import choice     # noqa: E402
import fold       # noqa: E402
O = 'G:/strehl-work/qf-review-pitfloor/keep/'
TAIL = [tuple(q) for q in json.load(open('G:/strehl-work/qf-pitfloor/window/be/w0/window.json'))['beta_and_power']]


class Kept:
    lift, tag = True, 'kept'

    def __init__(s, name):
        s.w = bench.Window('G:/strehl-work/tb3-window/store2/' + name)
        s.x, s.y, s.w2, s.h = s.w.about['rect']
        s.name, s.n = name, len(s.w.frames)
        s.w_, s.w = s.w, s.w2
        s.fr = [(f['beta'] + TAIL[0][0][len(f['beta']):], TAIL[0][1]) for f in s.w_.frames]

    def raw(s, j):
        return s.w_._read(j).astype(np.float32)

    def blend(s, k, sz):
        try:
            return torch.from_numpy(np.fromfile(O + '%s-off/chosen-card-%d.f32' % (s.name, k), '<f4').reshape(tuple(sz))).to(fold.DEV)
        except FileNotFoundError:
            print('no gate at size', k)
            return torch.ones(sz, device=fold.DEV)


T = choice.SETS['three']
ARMS = {'today': {}, 'rule cf': choice.RCF, 'scales hard': dict(scales=(1, 7)), 'cf from 1': T['cf from 1'], 'cf 1, sure': T['cf 1, sure'], 'cf, scales hard': choice.RCF | dict(scales=(1, 7)),
        'form .01': T['all, foreign .01'], 'form .03': T['all, foreign .03'], 'form .1': T['all, foreign .1'], 'form .03, no part 2': choice.RCF | dict(low=1, foreign=(.03, 2, (2, 3, 4), 1))}
print('beta beyond size 3 the same for all planes of the pit window:', len({tuple(q[0][4:]) for q in TAIL}))
for name in sys.argv[1:]:
    S, g, names = Kept(name), {}, list(ARMS)
    for i in range(0, len(names), 3):
        g |= {n: fold.picture(v) for n, v in fold.fold(S, {n: ARMS[n] for n in names[i:i + 3]})[0].items()}
        print(name, names[i:i + 3], flush=True)
    np.savez(O + name + '-replay.npz', **g)
