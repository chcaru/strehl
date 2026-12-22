"""Review of qf-closeupp0: light or detail? The signal and the noise of each stack read apart, on the same tiles.

    python -I twobytwo.py <out txt> [survey=<master> reg=<json survey -> night 11 frame>]

Stacks of night 11's slab on the same 32 planes, same lamp, same map kind, restoration off: 8 s or 1.3 s a shot, four
shots or one (e8x4, e8m1, e8m3, e13x4, e13m1, e13m3); R = the 32 planes between (8 s, four shots), which share no frame with
any of them; and the survey's whole-depth picture (another run, 1.3 s, one shot, step 45), brought onto the same grid.
Tiles: 256 px, green channel over its own mean, Hann, sharp in R (its fine power over the ground's), no clipping, each
moved onto R by an upsampled phase correlation (Fourier shift).
For independent noise the cross-power <X Y*> holds signal only. With E and R independent of X:
    signal power of X = <X R*><X E*> / <E R*>      (no noise in it, whatever the light)
    noise power of X  = <X X*> - the signal of the same exposure (see read())
E is the 8 s four-shot stack for the 1.3 s arms and the survey, and the 1.3 s four-shot stack for the 8 s arms.
CONTRAST is the square root of signal over e8x4's: 1 means the same detail is drawn with the same contrast, however noisy.
f10 is where signal over noise falls to 10 (the lane's measure); f10* the same with every arm given e8x4's noise, so only
the drawing of detail is left. Controls: e8x4 blurred by 0.6 px (contrast must fall as the blur says), e8x4 with white
noise to the 1.3 s single shot's level (contrast must stay 1 while f10 falls), a tile paired with another (signal 0).
"""
import json, sys
import cv2, numpy as np, tifffile
from skimage.registration import phase_cross_correlation
S = 'C:/strehl-scratch/impl/qf-review-closeupp0/runs/'
out = sys.argv[1]; o = dict(x.split('=', 1) for x in sys.argv[2:])
T = 256
L = []
def say(s=''):
    L.append(s); print(s, flush=True)
def load(p):
    return np.ascontiguousarray(tifffile.imread(p)[..., 1])
A = {k: load(S + k + '/master.tiff') for k in ('e8x4', 'e8m1', 'e8m3', 'e13x4', 'e13m1', 'e13m3', 'e8odd')}
if 'survey' in o:
    M = np.array(json.load(open(o['reg']))['M_close_to_wide'])          # survey -> night 11's full master
    A['survey'] = load(o['survey'])
R0 = A['e8odd']
rng = np.random.default_rng(3)
w = np.hanning(T)[:, None] * np.hanning(T)[None]
fy, fx = np.fft.fftfreq(T)[:, None], np.fft.rfftfreq(T)[None]
f = np.hypot(fy, fx)
E = np.arange(0, .5001, .025); C = .5 * (E[1:] + E[:-1]); ix = np.digitize(f, E) - 1
W2 = np.ones_like(f); W2[:, 1:T // 2] = 2
def rad(p):
    ok = ix < len(C)
    return np.bincount(ix[ok], (p * W2)[ok], len(C)) / np.bincount(ix[ok], W2[ok], len(C))
def place(k):
    """coarse shift/scale of stack k onto R: the anchors differ; found by matching once over the frame."""
    if k == 'e8odd':
        return np.eye(3)
    def u8(a):
        s = cv2.GaussianBlur(np.maximum(a, 0) ** .4, (0, 0), 1.2)[::2, ::2]
        m = cv2.GaussianBlur(s, (0, 0), 30)
        return np.clip(110 * s / (m + .02), 0, 255).astype(np.uint8)
    si = cv2.SIFT_create(nfeatures=8000)
    a, da = si.detectAndCompute(u8(R0), None); b, db = si.detectAndCompute(u8(A[k]), None)
    m = [p[0] for p in cv2.BFMatcher().knnMatch(da, db, k=2) if p[0].distance < .75 * p[1].distance]
    x = np.float64([a[q.queryIdx].pt for q in m]) * 2 + .5; y = np.float64([b[q.trainIdx].pt for q in m]) * 2 + .5
    H, inl = cv2.estimateAffinePartial2D(x, y, method=cv2.RANSAC, ransacReprojThreshold=2.0, maxIters=10000)
    s = np.hypot(H[0, 0], H[1, 0])
    say('   %-7s onto R: scale %.5f, rotation %+.2f mrad, %d matches kept of %d' % (k, s, 1e3 * np.arctan2(H[1, 0], H[0, 0]), inl.sum(), len(m)))
    return np.vstack([H, [0, 0, 1]])
say('placing each stack on R (the similarity is applied by Lanczos only for the survey; the others are shifted by tile)')
P = {k: place(k) for k in A}
if 'survey' in A:
    A['survey'] = cv2.warpAffine(A['survey'], P['survey'][:2], (R0.shape[1], R0.shape[0]), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
    P['survey'] = np.eye(3)
A['blur'] = cv2.GaussianBlur(A['e8x4'], (0, 0), .6); P['blur'] = P['e8x4']
A['x4 noisy'] = A['e8x4']; P['x4 noisy'] = P['e8x4']
names = list(A)
hi = np.percentile(R0, 99.99)
cand = []
for y in range(T, R0.shape[0] - 2 * T, T // 2):
    for x in range(T, R0.shape[1] - 2 * T, T // 2):
        t = R0[y:y + T, x:x + T]
        if t.mean() < .01 or t.max() > .9 * hi:
            continue
        q = np.abs(np.fft.rfft2((t / t.mean() - 1) * w)) ** 2
        cand.append((q[(f > .15) & (f < .25)].mean() / (w ** 2).sum(), y, x))
cand.sort(reverse=True)
pick = cand[:max(40, int(len(cand) * .25))]
F = {k: [] for k in names}
used = []
nsd = None
for _, y, x in pick:
    c = np.array([x + T / 2, y + T / 2, 1.0])
    r = R0[y:y + T, x:x + T]; r = r / r.mean() - 1
    got = {}
    for k in names:
        q = P[k] @ c
        x0, y0 = int(round(q[0] - T / 2)), int(round(q[1] - T / 2))
        if x0 < 0 or y0 < 0 or x0 + T > R0.shape[1] or y0 + T > R0.shape[0]:
            break
        t = A[k][y0:y0 + T, x0:x0 + T]
        if t.mean() < .003:
            break
        t = t / t.mean() - 1
        if k == 'x4 noisy':
            t = t + rng.normal(0, 1, t.shape) * noise_sd
        if k == 'e8x4':
            a, b = [A[z][int(round((P[z] @ c)[1] - T / 2)):, int(round((P[z] @ c)[0] - T / 2)):][:T, :T] for z in ('e13m1', 'e13m3')]
            d = a / a.mean() - b / b.mean(); d = d - cv2.GaussianBlur(d, (0, 0), 1)
            noise_sd = float(np.std(d) / np.sqrt(2) / .9)
        if k != 'e8odd':
            s, *_ = phase_cross_correlation(r * w, t * w, upsample_factor=20, normalization=None)
            if np.abs(s).max() > 6:
                break
            G = np.fft.rfft2(t * w) * np.exp(-2j * np.pi * (fy * s[0] + fx * s[1]))
        else:
            G = np.fft.rfft2(t * w)
        got[k] = G
    if len(got) < len(names):
        continue
    used.append((y, x))
    for k in names:
        F[k].append(got[k])
F = {k: np.array(v) for k, v in F.items()}
say('%d tiles of %d px (half overlapped), the quarter of the lit tiles with the most fine power in R' % (len(used), T))
nrm = (w ** 2).sum()
def cr(a, b, sh=0):
    return np.array([rad((p * np.conj(q)).real) for p, q in zip(F[a], np.roll(F[b], sh, 0))]) / nrm
CR = {}
def cross(a, b):
    k = tuple(sorted((a, b)))
    if k not in CR:
        CR[k] = cr(*k)
    return CR[k]
wit = {k: ('e13x4' if k in ('e8x4', 'e8m1', 'e8m3', 'blur', 'x4 noisy') else 'e8x4') for k in names if k != 'e8odd'}
def read(ix_):
    """Contrast (s) by the witnesses above. Noise by pairs of the SAME exposure, because an 8 s frame clips glints that a
    1.3 s frame does not, and that difference would count as noise: one-shot arms from members 1 and 3; four-shot arms from
    their power less those members' shared signal scaled by the contrast ratio (over S/N 50 that difference is not
    readable and is shown as 50+); the survey's as said below. Returned per arm: contrast squared x a common signal, noise."""
    m = lambda a, b: np.mean(cross(a, b)[ix_], 0)
    r, raw = {}, {}
    for k in wit:
        z = wit[k]
        raw[k] = m(k, 'e8odd') * m(k, z) / np.maximum(m(z, 'e8odd'), 1e-30)
    for k in wit:
        g = 'e13' if k in ('e13x4', 'e13m1', 'e13m3', 'survey') else 'e8'
        c = m(g + 'm1', g + 'm3')
        if k == 'survey':                # another session: scene differences would count as noise. Its noise is member
            top = (C > .38) & (C < .46)  # 1's at 1.3 s, scaled by the two powers where no signal is left
            q = c * raw[k] / np.maximum(raw['e13m1'], 1e-30)
            nz = (m('e13m1', 'e13m1') - c) * (m(k, k)[top] / (m('e13m1', 'e13m1') - c)[top]).mean()
            r[k] = (raw[k], nz, q)
            continue
        elif k in ('e8m1', 'e8m3', 'e13m1', 'e13m3'):
            q = c
        else:
            q = c * raw[k] / np.maximum(raw[g + 'm1'], 1e-30)
        r[k] = (raw[k], np.maximum(m(k, k) - q, 1e-12), q)
    r['N0'] = np.maximum(m('e8x4', 'e8x4') - raw['e8x4'], 1e-12)      # e8x4's noise by its two witnesses
    return r
def f10(s, n):
    q = s / np.maximum(n, 1e-30)
    for j in range(1, len(C)):
        if q[j] < 10:
            if q[j - 1] < 10: return C[j - 1]
            a, b = np.log(q[j - 1]), np.log(max(q[j], 1e-9))
            return C[j - 1] + (np.log(10) - a) / (b - a) * (C[j] - C[j - 1])
    return .5
full = read(np.arange(len(used)))
order = [k for k in ('e8x4', 'e13x4', 'e8m1', 'e8m3', 'e13m1', 'e13m3', 'survey', 'blur', 'x4 noisy') if k in full]
say(); say('CONTRAST of the drawn detail against e8x4 (no noise in the figure), by cycles/px')
say('   %-9s' % '' + ' '.join('%6.3f' % c for c in C[1:17]))
for k in order:
    q = np.sqrt(np.maximum(full[k][0], 0) / np.maximum(full['e8x4'][0], 1e-30))
    say('   %-9s' % k + ' '.join('%6.2f' % v for v in q[1:17]))
say('   blur due  ' + ' '.join('%6.2f' % np.exp(-2 * np.pi ** 2 * .36 * c * c) for c in C[1:17]))
say('SIGNAL OVER NOISE')
for k in order:
    q = full[k][2] / full[k][1]
    say('   %-9s' % k + ' '.join('   50+' if v > 50 or v < 0 else '%6.1f' % v for v in q[1:13]))
top = (C > .38) & (C < .46)
say('power where no signal is left (0.38 to 0.46), against e8x4: ' + ', '.join('%s %.1f' % (k, np.mean(cross(k, k), 0)[top].mean() / np.mean(cross('e8x4', 'e8x4'), 0)[top].mean()) for k in order))
sh = np.mean(cr('e8x4', 'e8odd', 1), 0) / np.mean(cross('e8x4', 'e8odd'), 0)
say('null, tiles paired wrongly: cross power %s of the true one' % ' '.join('%+.3f' % v for v in sh[1:17]))
bs = [np.random.default_rng(b).integers(0, len(used), len(used)) for b in range(200)]
B = [read(b) for b in bs]
say(); say('             f10, cycles/px [5 %, 95 %]        over the 1.3 s single shot     f10* (all with e8x4\'s noise)   over the 1.3 s single shot')
for k in order:
    v = f10(full[k][2], full[k][1]); g = f10(full[k][0], full['N0'])
    bv = np.array([f10(r[k][2], r[k][1]) for r in B]); bg = np.array([f10(r[k][0], r['N0']) for r in B])
    b1 = np.array([f10(r['e13m1'][2], r['e13m1'][1]) for r in B]); b2 = np.array([f10(r['e13m1'][0], r['N0']) for r in B])
    say('   %-9s %.3f [%.3f, %.3f]   %.2f [%.2f, %.2f]      %.3f [%.3f, %.3f]   %.2f [%.2f, %.2f]' % (
        k, v, *np.percentile(bv, [5, 95]), v / f10(full['e13m1'][2], full['e13m1'][1]), *np.percentile(bv / b1, [5, 95]), g, *np.percentile(bg, [5, 95]), g / f10(full['e13m1'][0], full['N0']), *np.percentile(bg / b2, [5, 95])))
np.savez('C:/strehl-scratch/impl/qf-review-closeupp0/work/twobytwo.npz', C=C, used=np.array(used), **{k.replace(' ', '_'): np.array(full[k]) for k in order})
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
