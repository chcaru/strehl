"""The glints that hold NEW weave in round 4: where, how strong, on what light, what the plane sharp there holds, which part of the form makes it.   WIN=beetle python weave5.py sheet.png"""
import os, sys, numpy as np, last5 as l, weave as W, bench, pathlib, sheet as sh; from orient import upright, grid, AT
WI = os.environ['WIN']; s = l.St(WI); X, Y = AT[WI]; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / WI).wide; c0 = W.weave(W.A); r4, m, L = l.make(s); v = upright(0, r4)[..., 1]; raw = upright(0, l.total(L))[..., 1]; c = W.weave(v); cr = W.weave(raw); x = (c > .04) & (c0 < .02) & W.halo; n = np.bincount(W.own[x], minlength=W.N + 1); mm = grid(m); lo, hi = upright(0, s.low)[..., 1], upright(0, s.high)[..., 1]
C2 = {k: W.weave(upright(0, l.make(s, C=k)[0])[..., 1]) for k in ('none', 'mean')}; Lz = [a.copy() for a in L]; Lz[0][:] = s.mean[0]; C2['whole 2 px size: mean'] = W.weave(upright(0, np.clip(l.total(Lz), s.low, s.high))[..., 1]); P = []
def planes(ci, cj, b):
    a = np.zeros(W.A.shape, 'f4'); h0, h1, j0, j1 = max(ci - 24, 0), ci + 24, max(cj - 24, 0), cj + 24; keep = W.si, W.sj; W.si, W.sj = W.si[h0:h1], W.sj[:, j0:j1]
    q = [W.weave(np.asarray(w.planes[k])[h0:h1, j0:j1, 1]) for k in range(len(w.planes))]; W.si, W.sj = keep; return np.array(q)
for g in np.argsort(-n):
    if n[g] < 30: break
    k = x & (W.own == g); i, j = np.nonzero(k); ci, cj = int(np.median(i)), int(np.median(j)); q = planes(ci, cj, 0); kk = k[max(ci - 24, 0):ci + 24, max(cj - 24, 0):cj + 24]; o = np.array([np.median(a[kk]) for a in q]); pl = sh.plane_at(WI, X + cj, Y + ci); P.append((X + cj, Y + ci, pl)); clamped = ((raw <= lo) | (raw >= hi))[k].mean()
    print('%d,%d: %d px, light %.0f DN, mask %.2f | weave: today %.3f, round 4 %.3f (before the clamp %.3f), no C %.3f, 2 px differences from the mean %.3f, whole 2 px from the mean %.3f | the plane by block %d %.3f; planes over .04: %d of %d, the most %.3f | px written by the clamp %.2f (today %.2f)' % (X + cj, Y + ci, n[g], np.median(v[k]), np.median(mm[k]), np.median(c0[k]), np.median(c[k]), np.median(cr[k]), *[np.median(a[k]) for a in C2.values()], pl, o[pl], (o > .04).sum(), len(o), o.max(), clamped, (upright(0, s.sum0)[..., 1] <= lo)[k].mean()), flush=True)
if len(sys.argv) > 1: sh.sheet(WI, P[:6], ['today', 'reviewed', 'round 4'], sys.argv[1], r=24, big=7)
