"""Where the sum falls: at haze blocks and clean blocks, per pyramid level, who carries the weight, what is taken, and the sum so far.

    python levels.py <pass> <rect> <out json> [<x,y of a block's corner, picture px> ...]
Each row is a level, coarsest first. All light is green in DN, a mean over the block of 16 x 16 level-0 px after the band was expanded to level 0,
so the rows add up exactly to the light of the result (before any clamp).
  planes     the three planes with the largest share of the weight in the block, with their share, and the weight's mean plane
  taken      the merged band there; sharp: the same band of the plane that is sharp there (the hunt's k)
  sum/sharp/least   the sum from the base down to here, the sharp plane's own, and the least over all planes of their own
  fine       at levels 0 to 2: the merged band projected on the sharp plane's band (1 all of it, 0 none)
Without places it takes every lost block and every held dark block of the rectangle and prints the means of both groups.
"""
import json
import sys

import numpy as np
import torch

import blocks as B
import fold as F

pas, r, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
R = B.Rect(r)
S = F.Stack(r, pas)
bands = S.bands()
nl = len(bands)
bl = lambda v: v.numpy()[:v.shape[0] // 16 * 16, :v.shape[1] // 16 * 16].reshape(v.shape[0] // 16, 16, v.shape[1] // 16, 16)  # noqa: E731


def up(v, k):
    for q in range(k - 1, -1, -1):
        v = F.expand(v, S.W[q].shape[1:])
    return v


if len(sys.argv) > 4:
    want = [tuple(int(v) for v in a.split(',')) for a in sys.argv[4:]]
    sel = {'%d,%d' % w: R.at(w[0], w[1], 32, 32) for w in want}
else:
    sel = {'lost': R.lost, 'held': R.held}
ky = np.repeat(np.repeat(R.k, 16, 0), 16, 1)
kt = torch.from_numpy(ky.astype(np.int64))
H, W = S.W[0].shape[1:]
kt = torch.nn.functional.pad(kt[None, None].float(), (0, W - kt.shape[1], 0, H - kt.shape[0]), mode='replicate')[0, 0].long()
rows = {n: [] for n in sel}
sumf, sums = torch.zeros(H, W), torch.zeros(H, W)
for k in range(nl - 1, -1, -1):
    tf = up(bands[k], k)
    # the sharp plane's band and the least of the planes' own Gaussians, both at level 0
    ts, least = torch.zeros(H, W), torch.full((H, W), 1e9)
    share = np.zeros((S.n, *R.k.shape), np.float32)
    den = S.W[k].double().sum(0)
    for j in range(S.n):
        m = kt == j
        if m.any():
            u = up(S.L['g'][k][j], k)
            ts[m] = u[m]
        least = torch.minimum(least, up(S.G['g'][k][j], k))
        share[j] = bl(up((S.W[k][j].double() / den.clamp(min=1e-300)).float(), k)).mean((1, 3))
    sumf += tf
    sums += ts
    f, s, a, b, c = (bl(v).mean((1, 3)) for v in (tf, ts, sumf, sums, least))
    fine = (bl(tf * ts).mean((1, 3)) / np.maximum(bl(ts * ts).mean((1, 3)), 1e-9)) if k < 3 else np.full(f.shape, np.nan)
    j = np.arange(S.n)[:, None, None]
    mp = (share * j).sum(0) / np.maximum(share.sum(0), 1e-9)
    near = np.where(np.abs(j - R.k) <= 5, share, 0).sum(0) / np.maximum(share.sum(0), 1e-9)
    blend = bl(up(S.blend[k], k)).mean((1, 3)) if S.blend[k] is not None else np.ones(f.shape)
    for n, w in sel.items():
        sh = share[:, w].mean(1)
        t = np.argsort(-sh)[:3]
        rows[n].append({'level': k, 'planes': [[int(q), round(float(sh[q]), 2)] for q in t], 'mean_plane': round(float(mp[w].mean()), 1),
                        'share_within_5_planes_of_sharp': round(float(near[w].mean()), 2), 'taken': round(float(f[w].mean()), 1), 'sharp': round(float(s[w].mean()), 1),
                        'sum': round(float(a[w].mean()), 1), 'sum_sharp': round(float(b[w].mean()), 1), 'least': round(float(c[w].mean()), 1),
                        'fine': None if k > 2 else round(float(np.median(fine[w])), 2), 'gate_selects': round(float(blend[w].mean()), 2)})
for n, w in sel.items():
    print('%s: %d blocks, sharp plane %.0f' % (n, w.sum(), np.median(R.k[w])))
    print('  lvl  planes (share)                      mean  near   taken   sharp |    sum   sharp   least | fine gate')
    for q in rows[n]:
        print('   %d   %-34s %5.1f %5.2f %7.1f %7.1f | %6.1f %7.1f %7.1f | %s %.2f' % (q['level'], ' '.join('%d(%.2f)' % tuple(v) for v in q['planes']), q['mean_plane'],
              q['share_within_5_planes_of_sharp'], q['taken'], q['sharp'], q['sum'], q['sum_sharp'], q['least'], q['fine'], q['gate_selects']))
json.dump(rows, open(out, 'w'), indent=1)
