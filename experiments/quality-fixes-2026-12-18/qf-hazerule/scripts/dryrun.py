"""run0b.py from end to end on made data of a tenth of the size, so that no name or shape is wrong when the lock is free.   python -B dryrun.py <out folder>

Two planes of depth in small crops, no capture file read. The figures mean nothing; only that every arm runs and every line is printed counts.
"""
import pathlib
import sys
import types

import numpy as np
import torch

sys.dont_write_bytecode = True
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
H, W, NJ = 576, 576, 24
rects = [(0, 512, W, H), (0, 512, W, H), (0, 512, W, H)]
bh, bw = H // 16, W // 16
rng = np.random.default_rng(0)
gen = torch.Generator().manual_seed(0)
import prep as Q  # noqa: E402


def made(r):
    size = [(H, W)]
    for _ in range(Q.NB):
        size.append(tuple((v + 1) // 2 for v in size[-1]))
    P = {'lo': torch.zeros(12, H, W) - 50, 'hi': torch.zeros(12, H, W) + 900, 'fine0': .1 * torch.randn((12, H, W), generator=gen), 'fine1': .1 * torch.randn((12, *size[1]), generator=gen)}
    for q in range(2, Q.NB + 1):
        z = (torch.arange(NJ).view(-1, 1, 1) - 12 - 4 * torch.linspace(-1, 1, size[q][1])).abs().expand(NJ, *size[q])
        P['e0_%d' % q] = 6 / (1 + z ** 2) * (1 + .3 * torch.rand((NJ, *size[q]), generator=gen))
        P['L%d' % q] = (8 if q < 7 else 60) * (1 + .2 * torch.randn((NJ, 12, *size[q]), generator=gen))
        P['L%d' % q] *= torch.where(torch.linspace(0, 1, size[q][1]) < 17 / 36, 1., .02)
        P['blend%d' % q] = torch.ones(size[q])
        if q < Q.NB:
            P['W%d' % q] = torch.exp(10 * torch.rand((NJ, *size[q]), generator=gen))
    return P


# the parts of rule.py that need the captured planes are put in as made ones
blocks, fold = types.ModuleType('blocks'), types.ModuleType('fold')
fold.SLOTS, fold.RECTS = {'g': [4, 1, 2, 11]}, rects


class Rect:
    def __init__(s, r, margin=192):
        m = margin // 16
        s.s = np.s_[:, :]
        s.k = np.full((bh, bw), 12)
        s.L = np.full((bh, bw), 20.)
        s.kd = np.random.default_rng(r).random((bh, bw)) * 1.3
        s.use = np.zeros((bh, bw), bool)
        s.use[m:-m, m:-m] = 1
        s.use &= on_
        s.bx, s.by = np.meshgrid(np.arange(bw) * 32, np.arange(bh) * 32)
        s.lost, s.held = s.use & (s.kd < .3), s.use & (s.kd > .8)

    def kept(s, g):
        return np.ones((bh, bw))


on_ = np.ones((bh, bw), bool)
on_[:, 17:] = 0
blocks.Rect, blocks.z, blocks.K = Rect, {'L': 0}, types.SimpleNamespace(animal=lambda v: on_)
sys.modules['blocks'], sys.modules['fold'] = blocks, fold
import rule as U  # noqa: E402

U.load = made
U.A = U.O = out
(out / 'prep').mkdir(exist_ok=True)
for r in range(3):
    cap = 100 + 10 * rng.standard_normal((H, W)).astype(np.float32)
    np.savez(out / 'prep' / ('cap%d.npz' % r), cap=cap, cb=U.band(cap))
    for n in 'rn':
        (100 + 3 * rng.standard_normal((12, H, W))).astype(np.float32).tofile(out / ('%s%d-default.f32' % (n, r)))
import run0b as T  # noqa: E402

for r in range(3):
    (out / 'res').mkdir(exist_ok=True)
    T.run(r, 'all', out / 'res')
T.lines(out / 'res')
