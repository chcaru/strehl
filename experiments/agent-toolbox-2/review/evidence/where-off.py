"""The error of the kept planes, looked at where the rule acts.   python -B where-off.py <folder of more.sh> <rules, comma> <crop> ...

more.rs wrote, for every rule, the picture decided from all planes, from the 16 strongest and from the kept planes (ratio 3), four green sites, before the restoration. Margin 192 as in the synthesis.
  off      the synthesis' own count: over 1 DN and over 1 % (its pass line: 0.5 %)
  acts     the share of values that the rule moves by that count
  missed   of those, the share where the kept planes are wrong by over a tenth of what the rule did there
  weight   sum of |error| over sum of |what the rule did|
  block    the block of 16 with the greatest mean error of green: picture px, today / rule from all planes / from kept planes
  flips    textured blocks whose verdict against their own sharp plane (detail error 0.1 better or worse than today) differs between all planes and kept planes, of all with a verdict"""
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
import numpy as np  # noqa: E402
from st import S  # noqa: E402

D = pathlib.Path('C:/strehl-scratch/impl')
FW, BD = D / 'qf-review-finewinners/dump', D / 'qf-review-haze/b/dump'
O = sys.argv[1] + '/'
SIZE = {'close0': (896, 896), 'jav0': (1280, 1376), 'dfly0': (1408, 1408), 'dfly1': (1040, 1024), 'gs0': (896, 1280), 'gs1': (768, 768)}
for t, f in (('close', FW / 'close'), ('weevil', FW / 'weevil'), ('butter', FW / 'butterfly')):
    S.RECTS[t] = [None] * 3
_f = S.folder
S.folder = lambda t: {'close': FW / 'close', 'weevil': FW / 'weevil', 'butter': FW / 'butterfly'}.get(t) or _f(t)
M, N = 192, 16


def sharp(crop):
    p = pathlib.Path(O) / ('sharp-%s.npz' % crop)
    if not p.exists():
        t, r = crop[:-1], int(crop[-1])
        w, h = SIZE.get(crop, (896, 896))
        if S.RECTS[t][r] is None:
            S.RECTS[t][r] = (0, 0, w, h)
        z = S.sharp(t, r)
        np.savez(p, k=z['k'], tex=z['tex'], cap=S.green(z['cap12']), cb=z['cb'])
    return np.load(p)


print('%-8s %-9s | %-8s %8s %8s %7s %7s %7s %9s | %-52s | %s' % ('crop', 'rule', 'kept', 'off', '>1 DN', 'acts', 'missed', 'weight', 'worst DN', 'worst block x,y in the crop: today, all, kept', 'flips (all says better / worse)'))
for crop in sys.argv[3:]:
    w, h = SIZE.get(crop, (896, 896))
    J = sharp(crop)
    bh, bw = h // N, w // N
    rd = lambda q, v: np.fromfile('%s%s-%s-%s.f32' % (O, crop, q, v), np.float32).reshape(4, h, w).astype(np.float64)  # noqa: E731
    i = np.s_[:, M:h - M, M:w - M]
    m_ = lambda a: a[:bh * N, :bw * N].reshape(bh, N, bw, N).mean((1, 3))  # noqa: E731
    inner = np.zeros((bh, bw), bool)
    inner[M // N:bh - M // N, M // N:bw - M // N] = 1
    cp = np.sqrt(m_(J['cb'].astype(np.float64) ** 2))
    E = lambda g: np.sqrt(m_((S.U.band(g.astype(np.float32))[:bh * N, :bw * N] - J['cb'].astype(np.float64)) ** 2)) / np.maximum(cp, 1e-9)  # noqa: E731
    today = rd('today', 'all')
    e0 = E(today.mean(0))
    for q in sys.argv[2].split(','):
        a = rd(q, 'all')
        do = np.abs(a - today)[i]
        act = (do > 1) & (do > .01 * np.abs(today[i]))
        ea = E(a.mean(0)) - e0
        for v in ('16', 'front'):
            b = rd(q, v)
            er = np.abs(b - a)[i]
            off = (er > 1) & (er > .01 * np.abs(a[i]))
            blk = np.where(inner, m_(np.abs(b - a).mean(0)), 0)
            y, x = np.unravel_index(blk.argmax(), blk.shape)
            eb = E(b.mean(0)) - e0
            u = J['tex'] & inner
            say = lambda e: np.where(e < -.1, -1, np.where(e > .1, 1, 0))  # noqa: E731
            sa, sb = say(ea), say(eb)
            some = u & ((sa != 0) | (sb != 0))
            print('%-8s %-9s | %-8s %7.4f%% %7.2f%% %6.1f%% %6.2f%% %7.4f %9.0f | %4d,%4d: %8.1f %8.1f %8.1f %21s | %d of %d (%d / %d)' % (
                crop, q, v, 100 * off.mean(), 100 * (er > 1).mean(), 100 * act.mean(), 100 * (er > .1 * do)[act].mean() if act.any() else 0, er.sum() / max(do.sum(), 1e-9), er.max(),
                x * N, y * N, m_(today.mean(0))[y, x], m_(a.mean(0))[y, x], m_(b.mean(0))[y, x], '', (some & (sa != sb)).sum(), some.sum(), (u & (sa < 0)).sum(), (u & (sa > 0)).sum()), flush=True)
