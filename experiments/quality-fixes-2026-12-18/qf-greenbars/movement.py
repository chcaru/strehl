"""movement.py CUT.npz MAP.txt GROUPS.json OUT.json : round two, lines 1 to 4 and the third question. See round-two-pass-lines.md."""
import json, sys
import numpy as np
from scipy.stats import mannwhitneyu, spearmanr
import four
M = np.float32([[2.87, -.34, -.17], [-.26, 1.89, -.24], [-.8, -1.28, 3.86]]); z = np.load(sys.argv[1]); S, num = z['S'], z['numbers']; K = json.load(open(sys.argv[1].replace('.npz', '.json'))); P, nb = K['places'], K['bars']; W = z['W']
at, (res, G) = four.placed(sys.argv[2]), four.record(sys.argv[3]); fr = [int(n) for n in num]; off = 0 if all(n in at for n in fr) and 0 in fr else 1; fr = [n - off for n in fr]; print('planes', len(fr), 'numbered from', off)
MID = 16
def q(c, i, j): v = np.maximum(c[i, j] @ M, 1); return v[1] / max(v[2], 20)
def s(c, way, i=None, j=None):
    i = len(c) // 2 if i is None else i; j = len(c) // 2 if j is None else j; a = q(c, i, j); n = (q(c, i, j - 1), q(c, i, j + 1)) if way == 'upright' else (q(c, i - 1, j), q(c, i + 1, j)); return a / max(*n, .02), a
has = lambda c, way, *ij: (lambda t: t[0] >= 1.1 and t[1] > 1)(s(c, way, *ij))
def new(c): m = len(c) // 2; return [w for w in ('upright', 'level') if any(has(c, w, m + a, m + b) for a in (-1, 0, 1) for b in (-1, 0, 1))]
mid = lambda p, h=4: p[MID - h:MID + h + 1, MID - h:MID + h + 1].astype(np.float64)
g = S[:, :, MID - 2:MID + 3, MID - 2:MID + 3, 1]; sh = np.sqrt((np.diff(g, axis=2) ** 2).sum((2, 3)) + (np.diff(g, axis=3) ** 2).sum((2, 3))); order = np.argsort(-sh, 0)[:5]
src = lambda n, k: four.source(at[fr[n]], k['x'], k['y']); srb = lambda n, k: four.source(at[fr[n]], k['x'], k['y'], True)
par = lambda t: (round(t[0]) % 2, round(t[1]) % 2)
out = {}
print('\nLINE 1. one of four shots moved; lights without a bar, by themselves in their sharpest plane')
like = [(m, order[0, m]) for m in range(nb, len(P)) if not new(mid(S[order[0, m], m]))]; print('lights', len(like)); SP = {m: four.spline(S[n, m]) for m, n in like}
zero = sum(bool(new(mid(S[n, m]) + four.moved(SP[m], np.zeros((4, 2)), src(n, P[m]), True, 4, srb(n, P[m])))) for m, n in like); print('nothing moved:', zero, 'get a bar'); T1 = []
for ax in (0, 1):
    for d in (.1, .25, .5, 1.):
        for comp in (False, True):
            c = [0, 0, 0]; st = []
            for m, n in like:
                for k in range(4):
                    for sg in (-1, 1):
                        r = np.zeros((4, 2)); r[k, ax] = sg * d; t = mid(S[n, m]) + four.moved(SP[m], r, src(n, P[m]), comp, 4, srb(n, P[m])); w = new(t); c[0] += 'upright' in w; c[1] += 'level' in w; c[2] += bool(w); st.append(max(s(t, v, 4 + a, 4 + b)[0] for v in ('upright', 'level') for a in (-1, 0, 1) for b in (-1, 0, 1)))
            N = len(like) * 8; T1.append([ 'yx'[ax], d, comp, c[2] / N, c[0] / N, c[1] / N, float(np.median(st))]); print(f'moved {d:4} along the picture\'s {"yx"[ax]}, {"put right" if comp else "not known"}: {c[2] / N:5.0%} get a bar (upright {c[0] / N:.0%}, level {c[1] / N:.0%}); s middle {np.median(st):.2f}')
out['line1'] = T1
print('\nLINE 3'); rows = []
def rms(r): return float(np.sqrt(((r - r.mean(0)) ** 2).sum(1).mean()))
for m, k in enumerate(P):
    if m < nb: n = next((int(o) for o in order[:, m] if has(mid(S[o, m]), k['way'])), int(order[0, m]))
    else: n = int(order[0, m])
    T = mid(S[n, m]); sp = four.spline(S[n, m]); r = res[fr[n]]; d = four.moved(sp, r, src(n, k), False, 4, srb(n, k)); dc = four.moved(sp, r, src(n, k), True, 4, srb(n, k))
    worst = min((s(T - four.moved(sp, r, (a, b)), k['way']) for a in (0, 1) for b in (0, 1)), key=lambda t: t[0] if t[1] > 1 else 0)
    rows.append(dict(x=k['x'], y=k['y'], way=k['way'], plane=int(num[n]), has=bool(has(T, k['way'])), s=s(T, k['way'])[0], known=s(T - d, k['way']), left=s(T - dc, k['way']), worst=worst, moved=rms(r), across=float(r[:, 1 if k['way'] == 'upright' else 0].std()), light=float((T[4, 4] @ M).max()), top=float(T[3:6, 3:6].max()), gets=bool(m >= nb and not new(T) and new(T + d)), getsc=bool(m >= nb and not new(T) and new(T + dc)), old=bool(new(T))))
B, C = rows[:nb], rows[nb:]; X = [b for b in B if b['has']]; print('bars that a plane of the five sharpest has:', len(X), 'of', nb)
gone = lambda t: t[0] < 1.1 or t[1] <= 1
print('a. go when the whole movement is taken out: worst odd-even', sum(gone(b['worst']) for b in X), '; as the map says', sum(gone(b['known']) for b in X), '; what is left after putting right', sum(gone(b['left']) for b in X))
f = np.array([np.log(b['s'] / b['known'][0]) for b in X]); fl = np.array([np.log(b['s'] / b['left'][0]) for b in X]); sv = np.log([b['s'] for b in X])
print('b. foretold towards a bar', int((f > 0).sum()), 'of', len(X), '; of what is left', int((fl > 0).sum())); print('c. rank agreement with s:', 'whole %.2f (p %.2f)' % tuple(spearmanr(f, sv)), 'left %.2f (p %.2f)' % tuple(spearmanr(fl, sv))); print('   share of ln s that movement makes, middle: whole %.3f, left %.3f; ln s middle %.2f' % (np.median(f), np.median(fl), np.median(sv)), '; largest whole %.2f left %.2f' % (abs(f).max(), abs(fl).max()))
for key in ('moved', 'across', 'light', 'top'): a, c = [b[key] for b in X], [b[key] for b in C]; print('d.' if key in ('moved', 'across') else '  ', key, 'bars %.3f like %.3f' % (np.median(a), np.median(c)), 'larger at bars p %.2f, two-sided p %.2f' % (mannwhitneyu(a, c, alternative='greater')[1], mannwhitneyu(a, c)[1]))
print('e. like lights', len(C), 'of them with a bar of their own in that plane', sum(c['old'] for c in C), '; get one from the whole movement', sum(c['gets'] for c in C), '; from what is left', sum(c['getsc'] for c in C)); out['bars'], out['like'] = B, C
print('\nLINE 4'); tot = hv = 0; diff = 0; fo, me = [], []; per = []
for m, k in enumerate(P[:nb]):
    if not B[m]['has']: continue
    t = [int(o) for o in order[:, m]]; me_n = next(o for o in t if num[o] == B[m]['plane']); o4 = [o for o in t if o != me_n and sh[o, m] >= .5 * sh[t[0], m]]; h = [bool(has(mid(S[o, m]), k['way'])) for o in o4]; tot += len(h); hv += sum(h); diff += sum(par(src(o, k)) != par(src(me_n, k)) for o in o4); per.append((sum(h), len(h)))
    a, b = [], []
    for o in [me_n] + o4: T = mid(S[o, m]); sp = four.spline(S[o, m]); a.append(np.log(s(T, k['way'])[0] / s(T - four.moved(sp, res[fr[o]], src(o, k), False, 4, srb(o, k)), k['way'])[0])); b.append(np.log(s(T, k['way'])[0]))
    if len(a) > 1: fo += list(np.array(a) - np.mean(a)); me += list(np.array(b) - np.mean(b))
print('other planes that count', tot, '; odd and even fall otherwise in', diff, '; have the bar', hv, f'= {hv / max(tot, 1):.0%}', per); print('plane to plane, foretold against measured: %.2f (p %.2f), n %d' % (*spearmanr(fo, me), len(fo)))
print('\nTHIRD. one shift of blue against green for all'); from scipy.ndimage import shift as sf; best = []
use = [m for m in range(nb) if B[m]['has']]; pn = {m: S[[int(v) for v in num].index(B[m]['plane']), m] for m in use}
for dy in np.arange(-1, 1.01, .25):
    for dx in np.arange(-1, 1.01, .25):
        if dx * dx + dy * dy > 1.001: continue
        g_ = 0
        for m in use: p = pn[m].astype(np.float64).copy(); p[..., 2] = sf(p[..., 2], (dy, dx), order=3, mode='nearest'); g_ += not has(mid(p), P[m]['way'])
        best.append((g_, float(dx), float(dy)))
best.sort(reverse=True); print('most bars gone by one shift:', best[:5], 'of', len(use)); out['third'] = best[:9]
json.dump(out, open(sys.argv[4], 'w'))
