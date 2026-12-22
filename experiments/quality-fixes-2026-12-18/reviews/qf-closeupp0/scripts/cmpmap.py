"""Review of qf-closeupp0: the engine's placement against siftfit.py's.

    python -I cmpmap.py <pairs.npz> <frames.csv: focus,g,rot,tx,ty[,ord_*]> <out txt>

1. Pair by pair: the inliers of each pair carried through the engine's relative map j <- i; what is left over at the
   features that are actually in focus in both (rms of the FITTED difference, so the features' own scatter is not counted),
   its largest value over the frame, and the difference in ln scale, rotation and shift.
2. My own whole-range solve: every fine pair (spans 1 to 8), weighted by its inliers' formal error, linear least squares on
   ln scale and rotation, then on the shifts. Gauge: frame 70 is the identity in both. Compared per frame, rms over the
   frame's 9 x 9 grid, plane px, and with rotation or scale taken out one at a time.
3. The same against the coarse pairs that jump 16 to 32 planes at once: which of the two is nearer to them.
"""
import sys
import numpy as np

pz, csv, out = sys.argv[1:4]
Z = np.load(pz, allow_pickle=True)
A, pts = Z['pairs'], Z['pts']
t = np.genfromtxt(csv, delimiter=',', names=True)
f = t['focus']; n = len(f)
PW, PH = 4752, 3168
G = np.array([x + 1j * y for x in np.linspace(-PW / 2, PW / 2, 9) for y in np.linspace(-PH / 2, PH / 2, 9)])
c = PW / 2 + 1j * PH / 2
L = []


def say(s=''):
    L.append(s); print(s)


def eng(p):
    a = (1 + t[p + 'g']) + 1j * t[p + 'rot']; b = t[p + 'tx'] + 1j * t[p + 'ty']
    r = 70
    A2 = a / a[r]
    return A2, b - A2 * b[r]


maps = {'in-focus': eng(''), 'ordinary': eng('ord_')} if 'ord_g' in t.dtype.names else {'engine': eng('')}


def rel(m, i, j):
    a, b = m
    q = a[j] / a[i]
    return q, b[j] - q * b[i]


i, j, kind = A[:, 0].astype(int), A[:, 1].astype(int), A[:, 2].astype(int)
al = np.exp(A[:, 3] + 1j * A[:, 4]); sh = A[:, 5] + 1j * A[:, 6]
fine = kind == 0
say('1. PAIRS, plane px: my fitted map against the engine\'s, at the matched features (rms) and over the whole frame (rms)')
for name, m in maps.items():
    for s in np.unique((j - i)[fine]):
        q = np.nonzero(fine & (j - i == s))[0]
        at, fr, dg, dr, ds = [], [], [], [], []
        for k in q:
            qa, qb = rel(m, i[k], j[k])
            z = pts[k][:, 0] + 1j * pts[k][:, 1] - c
            d = (al[k] - qa) * z + sh[k] - qb
            at.append(np.sqrt((np.abs(d) ** 2).mean()))
            e = (al[k] - qa) * G + sh[k] - qb
            fr.append(np.sqrt((np.abs(e) ** 2).mean()))
            dg.append(np.log(abs(al[k] / qa))); dr.append(np.angle(al[k] / qa)); ds.append(abs(d.mean()))
        at, fr = np.array(at), np.array(fr)
        w = np.array_split(np.arange(len(q)), 6)
        say('%-8s span %d: at features median %.2f, 90th %.2f, worst %.2f (pair from %.0f); whole frame median %.2f | by sixth of the range: %s | mean ln scale off %+.1e, rotation off %+.1e a pair' % (
            name, s, np.median(at), np.percentile(at, 90), at.max(), f[i[q[at.argmax()]]], np.median(fr), ' '.join('%.2f' % np.median(at[v]) for v in w), np.mean(dg), np.mean(dr)))
# own solve
def solve(w):
    I, J = i[w], j[w]
    sp = np.maximum(np.hypot(A[w, 9], A[w, 10]), 1)
    wt = np.sqrt(A[w, 7]) / A[w, 8]
    D = np.zeros((len(I) + 1, n)); D[np.arange(len(I)), J] = 1; D[np.arange(len(I)), I] = -1; D[-1, 70] = 1e3
    W = np.r_[wt * sp / 1000, 1]
    x = np.linalg.lstsq(D * W[:, None], np.r_[A[w, 3] + 1j * A[w, 4], 0] * W, rcond=None)[0]
    al_ = np.exp(x)
    for _ in range(3):      # robust: weights from the residuals
        r = np.abs(D[:-1] @ x - (A[w, 3] + 1j * A[w, 4])) * W[:-1]
        W[:-1] *= 1 / np.sqrt(1 + (r / (3 * np.median(r) + 1e-12)) ** 2)
        x = np.linalg.lstsq(D * W[:, None], np.r_[A[w, 3] + 1j * A[w, 4], 0] * W, rcond=None)[0]
    al_ = np.exp(x)
    E = np.zeros((len(I) + 1, n), complex)
    E[np.arange(len(I)), J] = 1; E[np.arange(len(I)), I] = -al[w]; E[-1, 70] = 1e3
    # shift at the features' centroid, so that a scale error does not leak
    cen = np.array([(pts[k][:, 0].mean() + 1j * pts[k][:, 1].mean()) - c for k in w])
    q = al_[J] / al_[I]
    rhs = sh[w] + (al[w] - q) * cen
    E[np.arange(len(I)), I] = -q
    V = np.r_[wt, 1]
    b = np.linalg.lstsq(E * V[:, None], np.r_[rhs, 0] * V, rcond=None)[0]
    return al_, b


ok = np.nonzero(fine & (A[:, 7] >= 30))[0]
mine = solve(ok)
odd = solve(ok[(j - i)[ok] % 2 == 1]); short = solve(ok[(j - i)[ok] <= 2]); longs = solve(ok[(j - i)[ok] >= 3])
say(); say('2. WHOLE RANGE, gauge frame 70 (focus %.0f), plane px, rms over the frame. My solve: %d pairs' % (f[70], len(ok)))
say('   ln scale end to end: mine %+.4f; ' % np.log(abs(mine[0][-1] / mine[0][4])) + '; '.join('%s %+.4f' % (k, np.log(abs(m[0][-1] / m[0][4]))) for k, m in maps.items()) + ' (frames 4 to 140)')
say('   rotation end to end, mrad: mine %+.2f (spans 1-2 %+.2f, spans 3-8 %+.2f); ' % (1e3 * np.angle(mine[0][-1] / mine[0][4]), 1e3 * np.angle(short[0][-1] / short[0][4]), 1e3 * np.angle(longs[0][-1] / longs[0][4])) + '; '.join('%s %+.2f' % (k, 1e3 * np.angle(m[0][-1] / m[0][4])) for k, m in maps.items()))


def cmp(a, b, fr):
    D = (a[0] - b[0])[:, None] * G + (a[1] - b[1])[:, None]
    r = np.sqrt((np.abs(D) ** 2).mean(1)); s = np.r_[np.sqrt((np.abs(np.diff(D, axis=0)) ** 2).mean(1)), 0]
    s3 = np.r_[np.sqrt((np.abs(D[3:] - D[:-3]) ** 2).mean(1)), 0, 0, 0]
    return r[fr], s[fr], s3[fr]


bands = np.array_split(np.arange(4, n), 6)
say('   %-34s %s   whole' % ('focus from', ' '.join('%11.0f' % f[b[0]] for b in bands)))
for lab, a, b in [('%s - mine' % k, m, mine) for k, m in maps.items()] + [('my spans 1-2 against my spans 3-8', short, longs)]:
    for nm, ix in (('placed', 0), ('step', 1), ('over 3 planes', 2)):
        say('   %-34s %s   %.2f' % (lab + ', ' + nm, ' '.join('%11.2f' % np.sqrt((cmp(a, b, v)[ix] ** 2).mean()) for v in bands), np.sqrt((cmp(a, b, np.arange(4, n))[ix] ** 2).mean())))
for k, m in maps.items():
    # what part is rotation: give the engine my rotation, keep its scale and its shift at the centre
    r2 = (np.abs(m[0]) * np.exp(1j * np.angle(mine[0])), m[1])
    s2 = (np.abs(mine[0]) * np.exp(1j * np.angle(m[0])), m[1])
    r = lambda q: np.sqrt((cmp(q, mine, np.arange(4, n))[0] ** 2).mean())
    say('   %s: placed %.2f; with my rotation %.2f; with my scale %.2f; with both (shift alone) %.2f' % (k, r(m), r(r2), r(s2), r((mine[0], m[1]))))
say(); say('3. COARSE PAIRS (defocused structure, 8 to 32 planes at once): median left-over at their features, plane px')
for s in np.unique((j - i)[~fine]):
    q = np.nonzero(~fine & (j - i == s) & (A[:, 7] >= 30))[0]
    if len(q) < 5:
        continue
    o = []
    for name, m in [('mine', mine)] + list(maps.items()):
        v = []
        for k in q:
            qa, qb = rel(m, i[k], j[k]); z = pts[k][:, 0] + 1j * pts[k][:, 1] - c
            v.append(np.sqrt((np.abs((al[k] - qa) * z + sh[k] - qb) ** 2).mean()))
        o.append('%s %.2f' % (name, np.median(v)))
    say('   span %d, %d pairs: %s; coarse rotation less mine %+.2f mrad, less the in-focus map\'s %+.2f mrad (medians)' % (s, len(q), ', '.join(o),
        1e3 * np.median([np.angle(al[k] / rel(mine, i[k], j[k])[0]) for k in q]), 1e3 * np.median([np.angle(al[k] / rel(list(maps.values())[0], i[k], j[k])[0]) for k in q])))
u = (f - f[70]) / 1000
ls = np.log(np.abs(mine[0]))
for d in (1, 2, 3, 5):
    r = ls[4:] - np.polyval(np.polyfit(u[4:], ls[4:], d), u[4:])
    say('   my ln scale against focus, polynomial of degree %d: rest %.1f ppm rms, %.2f plane px at a corner; largest %.2f px at %.0f' % (d, 1e6 * r.std(), 2856 * r.std(), 2856 * np.abs(r).max(), f[4:][np.abs(r).argmax()]))
np.savetxt(out.replace('.txt', '-mine.csv'), np.c_[f, np.abs(mine[0]) * np.cos(np.angle(mine[0])) - 1, np.imag(mine[0]), mine[1].real, mine[1].imag], delimiter=',', header='focus,g,rot,tx,ty', comments='', fmt=['%.0f', '%.6e', '%.6e', '%.4f', '%.4f'])
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
