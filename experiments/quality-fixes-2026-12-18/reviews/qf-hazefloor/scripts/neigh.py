"""Do the loose blocks hide a loss?  A reference that does not need the block's own sharp plane.   python -B neigh.py <tag>:<rect> ...      under the lock, 8 GB

In the review's replay (dumped planes, before the restoration). Depth of a block = the median sharp plane of the firm blocks within 5 blocks, where there are 8 or more and
half of them lie within 4 planes. Reference = of the planes within 3 of that depth the one with the most detail in this block. So a glint of another depth cannot be the
reference, unless its neighbours are wrong too. Then as before: E, error of detail over the reference's; light, signed. Kept = the floor's share of the rule's gain."""
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'qf-hazerule' / 'scripts'))
import st as T  # noqa: E402
from st import S  # noqa: E402
from stageb import U  # noqa: E402

G = 'G:/strehl-work/qf-review-hazerule/out/guardf-%s%d-%s.npy'
SCAN = {'st': 'G:/strehl-work/qf-review-hazerule/scan/stA', 'dfly': 'C:/strehl-scratch/impl/qf-review-flakeline/scans/dfly', 'ggs': 'C:/strehl-scratch/impl/qf-review-flakeline/scans/ggs',
        'gs': 'C:/strehl-scratch/impl/qf-review-haze/b/scan/gs', 'jav': 'C:/strehl-scratch/impl/qf-review-hazerule/scan/jav'}
ARMS = ('default', 'slots', 'slots,_floor_0.04')
for a in sys.argv[1:]:
    tag, r = a.split(':')
    r = int(r)
    J = T.Judge(tag, r)
    bh, bw = J.bh, J.bw
    x, y, w, h = S.RECTS[tag][r]
    pick = lambda n: np.array((lambda v: v if v.ndim == 2 else v[1])(np.load(SCAN[tag] + '/' + n, mmap_mode='r'))[y:y + h, x:x + w], np.float32)  # noqa: E731
    c, d = pick('refc.npy'), pick('refc6.npy')
    bc = U.band(c)[:bh * 16, :bw * 16]
    sR = J.rms(bc)
    E = J.rms(U.band(d)[:bh * 16, :bw * 16] - bc) / np.maximum(sR, 1e-9)
    dl = np.abs(J.mean(d[:bh * 16, :bw * 16]) / np.maximum(J.mean(c[:bh * 16, :bw * 16]), 1e-6) - 1)
    firm = J.tex & (E < .15) & (dl < .03)
    pad = np.pad(np.where(firm, J.k, np.nan).astype(float), 5, constant_values=np.nan)
    v = np.lib.stride_tricks.sliding_window_view(pad, (11, 11)).reshape(bh, bw, -1)
    import warnings
    warnings.simplefilter('ignore')
    n = np.isfinite(v).sum(-1)
    q1, D, q3 = np.nanpercentile(v, (25, 50, 75), axis=-1)
    has = J.inner & (n >= 8) & (q3 - q1 <= 4)
    fr, last, _ = S.notes(tag)
    best, ref, rb, own, kn = np.zeros((bh, bw)), np.zeros((bh * 16, bw * 16), np.float32), None, None, np.zeros((bh, bw), int)
    rb = np.zeros_like(ref)
    up = lambda m: np.repeat(np.repeat(m, 16, 0), 16, 1)  # noqa: E731
    for j in range(len(fr)):
        near = has & (np.abs(D - j) <= 3)
        if not near.any():
            continue
        g = S.green(S.frame(tag, r, j, last)[:12])[:bh * 16, :bw * 16]
        b = U.band(g)
        s = J.rms(b)
        t = near & (s > best)
        best[t], kn[t] = s[t], j
        m = up(t)
        ref[m], rb[m] = g[m], b[m]
    light = J.mean(ref)
    noise = .3 * np.sqrt(.202 * light.clip(0) + .9)
    tex = has & (best > 2.5 * noise)
    e, li = [], []
    for n in ARMS:
        g = np.load(G % (tag, r, n))
        e.append(J.rms(U.band(g)[:bh * 16, :bw * 16] - rb) / np.maximum(best, 1e-9))
        li.append(J.mean(g[:bh * 16, :bw * 16]) / np.maximum(light, 1e-3) - 1)
    con = best / np.maximum(light, 1e-3)
    fail = tex & (e[0] > .5)
    print('%s%d: blocks with a depth from their neighbours %d of %d; textured there %d, of these loose %d; own sharp plane over 6 planes away in %d of the loose' % (
        tag, r, has.sum(), J.inner.sum(), tex.sum(), (tex & ~firm).sum(), (tex & ~firm & (np.abs(J.k - D) > 6)).sum()))
    for name, k in (('default fails', fail), ('  firm', fail & firm), ('  loose', fail & ~firm), ('  its own reference far off', fail & (np.abs(J.k - D) > 6)), ('  contrast under 8 %', fail & (con < .08)), ('all textured', tex)):
        if k.sum() < 5:
            print('   %-28s %5d' % (name, k.sum()))
            continue
        me, av = [np.median(v[k]) for v in e], [np.minimum(v[k], 1.5).mean() for v in e]
        l = [100 * np.median(np.abs(v[k])) for v in li]
        print('   %-28s %5d | mean E %.3f, %.3f, %.3f, kept %4.0f %% | median %.3f, %.3f, %.3f | light off %.1f, %.1f, %.1f %% | worse than the default by 0.1: rule %d, floor %d; floor worse than the rule %d, better %d' % (
            name, k.sum(), *av, 100 * (av[0] - av[2]) / (av[0] - av[1]) if abs(av[0] - av[1]) > 1e-4 else float('nan'), *me, *l, (e[1] - e[0] > .1)[k].sum(), (e[2] - e[0] > .1)[k].sum(), (e[2] - e[1] > .1)[k].sum(), (e[1] - e[2] > .1)[k].sum()))
    z = np.where(tex, e[2] - e[1], -9)
    o = np.argsort(-z.ravel())[:5]
    print('   most given up: ' + '; '.join('%d,%d (%.2f, %.2f, %.2f; %.0f DN, contrast %.2f, plane %d)' % (J.bx[p], J.by[p], *(v[p] for v in e), light[p], con[p], kn[p]) for p in zip(*np.unravel_index(o, tex.shape))))
