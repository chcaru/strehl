"""Diagnosis arms on the crop: which part of the lost texture is lost in the election, and which in the sum and its clamp.

    python arms.py <pass> <rect> <out json> [save folder]
Forced arms use the hunt's own map of the sharp plane (32 px blocks, holes filled from the nearest textured block): an answer from outside, a
bracket and not a remedy. `fine` = levels 0 to 2, `coarse` = levels 3 to 6 and the base. The clamp here acts on the mean of the four green
sites, to the mean of their bounds; the program clamps each site.
"""
import json
import pathlib
import sys

import numpy as np
import torch
from scipy.ndimage import distance_transform_edt

import blocks as B
import fold as F

pas, r, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
save = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else None
R = B.Rect(r)
S = F.Stack(r, pas)
sl = F.SLOTS['g']
lo, hi = S.site_lo[sl].mean(0), S.site_hi[sl].mean(0)
H, W = lo.shape
x, y = F.RECTS[r][:2]
full_tex = B.use_[R.s]                              # textured blocks, margin included
idx = distance_transform_edt(~full_tex, return_distances=False, return_indices=True)
kmap = B.k_[R.s][tuple(idx)].astype(np.int64)
kt = torch.from_numpy(np.repeat(np.repeat(kmap, 16, 0), 16, 1))
kt = torch.nn.functional.pad(kt[None, None].float(), (0, W - kt.shape[1], 0, H - kt.shape[0]), mode='replicate')[0, 0].long()


def spread(at):
    """Weights at every level from a level-0 rule: at(j) gives plane j's level-0 weight."""
    out = [torch.empty_like(w) for w in S.W]
    for j in range(S.n):
        g = at(j).float()
        for k in range(len(out)):
            out[k][j] = g
            if k < len(out) - 1:
                g = F.reduce(g)
    return out


force = spread(lambda j: kt == j)


def window(n):
    """Every level's own weights, only from planes within n of the sharp plane's map (a taper of 2)."""
    m = spread(lambda j: ((n + 2 - (kt - j).abs()) / 2.).clamp(0, 1))
    return [a * b for a, b in zip(S.W, m)]


def part(fine, coarse, cut=3):
    return [fine[k] if k < cut else coarse[k] for k in range(len(fine))]


ARMS = {
    'default': (S.W, True),
    'fine forced to the sharp plane, coarse as today': (part(force, S.W), False),
    'coarse and base forced, fine as today': (part(S.W, force), False),
    'base alone forced': (part(S.W, force, 7), False),
    'levels 5, 6 and base forced': (part(S.W, force, 5), False),
    'every level forced': (force, False),
    'window of 5 planes at every level': (window(5), True),
    'window of 10 planes at every level': (window(10), True),
    'window of 10 planes, coarse only': (part(S.W, window(10)), True),
    'window of 10 planes, fine only': (part(window(10), S.W), True),
}
sharp_light = torch.zeros(H, W)
for j in range(S.n):
    sharp_light = torch.where(kt == j, S.G['g'][0][j], sharp_light)
res = {}
if save:
    save.mkdir(exist_ok=True)
    np.save(save / ('sharplight-r%d.npy' % r), sharp_light.numpy())
dev = F.quad(F.finish(r))
groups = {**{n: R.at(*b) & R.use for n, b in B.PLACES[r].items()}, 'lost by default (master)': R.lost, 'held, dark': R.held}
mean = lambda v: v[:H // 16 * 16, :W // 16 * 16].reshape(H // 16, 16, W // 16, 16).mean((1, 3))  # noqa: E731


def report(name, g):
    q = R.kept(g.numpy())
    print('== %s' % name)
    res[name] = {}
    ls, lg = mean(sharp_light).numpy(), mean(g).numpy()
    under = mean((g < lo - .01).float()).numpy()
    zero = mean((g <= 0).float()).numpy()
    for n, w in groups.items():
        print('   ', B.line(n, q, w), '| light over the sharp plane %.2f | under the range %4.1f %%, at or under zero %4.1f %%' % (
            np.median(lg[w] / ls[w]), 100 * under[w].mean(), 100 * zero[w].mean()))
        res[name][n] = {'blocks': int(w.sum()), 'median': float(np.median(q[w])), 'u3': float((q[w] < .3).mean()), 'u6': float((q[w] < .6).mean()),
                        'light': float(np.median(lg[w] / ls[w])), 'under_range': float(under[w].mean()), 'zero': float(zero[w].mean())}
    if save:
        np.save(save / ('r%d-%s.npy' % (r, name.replace(' | ', '_').replace(' ', '-').replace(',', ''))), g.numpy())


report('the sharp plane itself', sharp_light)
report('the device, clamped (the program)', dev)
for n, (w, bl) in ARMS.items():
    g = S.running(S.bands(W=w, blend=bl))[0]
    report(n + ' | no clamp', g)
    report(n + ' | clamped', torch.minimum(torch.maximum(g, lo), hi))
json.dump(res, open(out, 'w'), indent=1)
