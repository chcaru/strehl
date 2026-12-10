"""Fork for the root, P4: an exact (de-aliasing) assembly of a four-shot group, against the nominal one.

  python -X faulthandler exactassembly.py extract  <capture folder>            # CFA crops of every group
  python -X faulthandler exactassembly.py plant                                # controls on a planted scene
  python -X faulthandler exactassembly.py assemble [--workers 6]               # three assemblies per group
  python -X faulthandler exactassembly.py score    <out.json>                  # fusion.md 3.9's unit

Data: stillD-100-3.2 (30 four-shot groups of one still scene, 3.2 s, ISO 100, f/8). Tiles: the fusion lane's
fusion/results/member-tiles.json (14 textured in-focus tiles, 36 flat or defocused ones), read as photosite
coordinates of the active area. Member positions: rig/results-memberstack-stillD.json (the scene displacement
d_k of members 2-4 against member 1, photosites (y, x); member k's photosite q sees the scene point that
member 1's photosite q + d_k sees; nominal [[0,0],[1,0],[1,-1],[0,-1]]).

The three assemblies of one colour on a tile of N = 480 photosites (the 384 px tile and 48 px all round):

(a) nominal: every sample is placed at its nominal whole photosite (green: the two samples a point gets are
    averaged). This is what a four-shot assembly does when it trusts the sequence.
(b) first order (an EMULATION, not the engine's code): (a), with every sample corrected by its member's
    residual times the gradient of (a)'s picture (Fourier derivative, cut at 0.47 cycles/px), one pass.
(c) exact: each member and CFA site gives a lattice of period 2 at its true place. Per frequency m of that
    lattice the four aliases X(m + a N/2) are solved from the four (red) or eight (green) lattices' spectra,
        V_r[m] = 1/4 * sum_a X[m + a N/2] * exp(2 pi i f_a . (c_r + d_k)),   f_a the wrapped frequency,
    by regularised least squares: an alias with |f| > 0.47 cycles/px is taken as empty, the others carry a
    fixed prior (signal over one plane's noise by frequency, the same table for every tile, so the estimator
    is one linear operator on textured and flat tiles alike and the flat tiles calibrate its noise).
    Window edge: the mean is removed and the samples are tapered by a cosine edge over the 48 px margin,
    evaluated at each sample's TRUE position, so the windowed scene is what is solved for; only the central
    384 px, where the taper is 1, are kept, and the score reads the central 256 of those under a Hann window.

Member positions on a textured tile are refined on that tile (phase correlation of the 2 x 2 binned members,
band 0.03-0.15 cycles/photosite, up-sampling 200); flat tiles take the group's position from the JSON.

Score (fusion.md 3.9, fusion/member.py): for a pair of groups, the ring power of the difference of their
assembled tiles after one gain and one rigid shift per tile and pair, over what the same pair shows on the
flat tiles at the tile's level through the same assembly (a fit a L + b with the pair's noise spectrum).
1.00 = the two planes differ by sensor noise alone.
"""
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
FUS = HERE.parent / 'fusion'
sys.path.insert(0, str(FUS))
SCR = pathlib.Path('C:/strehl-scratch/frontier/exact')
os.environ.setdefault('AUDIT_SCRATCH', str(SCR / 'audit-tmp'))

N, P, CROP = 480, 48, 384
T, M = 256, 64
FCUT = 0.47
GAIN, READ = 0.400, 3.3                       # DN per electron, electrons rms (ISO 100)
BANDS = [(0.05, 0.15), (0.15, 0.20), (0.20, 0.25), (0.25, 0.30), (0.30, 0.35)]
SEQ = np.array([[0, 0], [1, 0], [1, -1], [0, -1]], float)
# prior: signal power over one plane's noise power, by radial frequency (fusion.md 3.9's figures for 3.2 s
# through 0.35, extended by hand to the cut). The same for every tile.
PRIOR_F = np.array([0.0, 0.05, 0.10, 0.175, 0.225, 0.275, 0.325, 0.375, 0.425, 0.47])
PRIOR_S = np.array([1e5, 5000, 1858, 793, 539, 183, 44, 10, 3, 1.0])

fy1 = np.fft.fftfreq(N)
FYN = fy1[:, None] * np.ones((1, N))
FXN = fy1[None, :] * np.ones((N, 1))
FRN = np.hypot(FYN, FXN)
H2 = N // 2
MY, MX = np.meshgrid(np.arange(H2), np.arange(H2), indexing='ij')
ALIAS = [(0, 0), (0, 1), (1, 0), (1, 1)]
fyT = np.fft.fftfreq(T)
FRT = np.hypot(fyT[:, None] * np.ones((1, T)), fyT[None, :] * np.ones((T, 1)))
HANN = np.hanning(T)[:, None] * np.hanning(T)[None, :]
HSUM = float((HANN ** 2).sum())


def sites(pattern, colour):
    want = {'red': ('R',), 'green': ('G1', 'G2'), 'blue': ('B',)}[colour]
    return [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] in want]


def taper(t):
    """Cosine edge over the margin, 1 inside; t in photosites of the N tile (may be fractional)."""
    t = np.asarray(t, float)
    lo = np.clip((t + 0.5) / P, 0, 1)
    hi = np.clip((N - 0.5 - t) / P, 0, 1)
    return 0.5 * (1 - np.cos(np.pi * lo)) * 0.5 * (1 - np.cos(np.pi * hi))


def prior_lambda(fr):
    s = np.exp(np.interp(fr, PRIOR_F, np.log(PRIOR_S)))
    lam = 1.0 / (4.0 * s)
    return np.where(fr > FCUT, 1e9, lam)


LAM = np.stack([prior_lambda(FRN[MY + ay * H2, MX + ax * H2]) for ay, ax in ALIAS], -1)      # (H2, H2, 4)
INBAND = np.stack([FRN[MY + ay * H2, MX + ax * H2] <= FCUT for ay, ax in ALIAS], -1)


def system(d, st):
    """A (H2, H2, R, 4) for the rows (member k, site c) of one colour at member displacements d (4, 2)."""
    rows = []
    for k in range(4):
        for cy, cx in st:
            py, px = cy + d[k, 0], cx + d[k, 1]
            rows.append(np.stack([0.25 * np.exp(2j * np.pi * (FYN[MY + ay * H2, MX + ax * H2] * py + FXN[MY + ay * H2, MX + ax * H2] * px))
                                  for ay, ax in ALIAS], -1))
    return np.stack(rows, -2)


def exact(crops, d, st, lam_scale=1.0, noise_map=False):
    """crops (4, N, N) flux-normalised; d (4, 2); st the colour's sites. -> picture (N, N), valid where the taper is 1.
    With noise_map: also the estimator's noise power per frequency over the nominal assembly's, (N, N)."""
    mu = float(np.mean([crops[k][cy::2, cx::2].mean() for k in range(4) for cy, cx in st]))
    V = []
    for k in range(4):
        for cy, cx in st:
            yy = cy + 2 * np.arange(H2) + d[k, 0]
            xx = cx + 2 * np.arange(H2) + d[k, 1]
            w = taper(yy)[:, None] * taper(xx)[None, :]
            V.append(np.fft.fft2((crops[k][cy::2, cx::2] - mu) * w))
    V = np.stack(V, -1)                                           # (H2, H2, R)
    A = system(d, st)
    AH = np.conj(np.swapaxes(A, -1, -2))
    Mx = AH @ A
    idx = np.arange(4)
    Mx[..., idx, idx] += LAM * lam_scale
    G = np.linalg.solve(Mx, AH)                                   # (H2, H2, 4, R)
    Z = (G @ V[..., None])[..., 0]
    Zf = np.zeros((N, N), complex)
    for a, (ay, ax) in enumerate(ALIAS):
        Zf[MY + ay * H2, MX + ax * H2] = Z[..., a]
    out = mu + np.fft.ifft2(Zf).real
    if not noise_map:
        return out
    nominal = 4.0 if len(st) == 1 else 2.0
    gg = np.real(np.einsum('...ar,...ar->...a', G, np.conj(G))) / nominal
    nm = np.zeros((N, N))
    for a, (ay, ax) in enumerate(ALIAS):
        nm[MY + ay * H2, MX + ax * H2] = gg[..., a]
    return out, nm


def nominal(crops, st, resid=None, grad=None):
    """Placement at the nominal whole photosites. With resid (4, 2) and grad (gy, gx): first-order correction."""
    acc = np.zeros((N, N))
    cnt = np.zeros((N, N))
    for k in range(4):
        sy, sx = int(SEQ[k, 0]), int(SEQ[k, 1])
        for cy, cx in st:
            py = cy + 2 * np.arange(H2) + sy
            px = cx + 2 * np.arange(H2) + sx
            oky = (py >= 0) & (py < N)
            okx = (px >= 0) & (px < N)
            v = crops[k][cy::2, cx::2][np.ix_(oky, okx)].astype(float)
            iy, ix = np.ix_(py[oky], px[okx])
            if resid is not None:
                v = v - resid[k, 0] * grad[0][iy, ix] - resid[k, 1] * grad[1][iy, ix]
            acc[iy, ix] += v
            cnt[iy, ix] += 1
    return acc / np.maximum(cnt, 1)


def gradient(img):
    w = taper(np.arange(N))[:, None] * taper(np.arange(N))[None, :]
    mu = img[P:N - P, P:N - P].mean()
    F = np.fft.fft2((img - mu) * w) * (FRN <= FCUT)
    return np.fft.ifft2(F * 2j * np.pi * FYN).real, np.fft.ifft2(F * 2j * np.pi * FXN).real


_BPB = None


def refine(crops, d0):
    """Member displacements on this tile: phase correlation of the 2 x 2 binned members against member 1."""
    global _BPB
    from skimage.registration import phase_cross_correlation
    if _BPB is None:
        f = np.fft.fftfreq(H2)
        fr = np.hypot(f[:, None], f[None, :])
        _BPB = ((fr > 0.06) & (fr < 0.30)).astype(float)          # cycles per binned cell = 0.03-0.15 cycles/photosite
    wb = np.hanning(H2)[:, None] * np.hanning(H2)[None, :]
    bins = [c[0::2, 0::2] + c[1::2, 0::2] + c[0::2, 1::2] + c[1::2, 1::2] for c in crops]
    ref = np.fft.ifft2(np.fft.fft2((bins[0] - bins[0].mean()) * wb) * _BPB).real
    d = np.zeros((4, 2))
    for k in (1, 2, 3):
        mov = np.fft.ifft2(np.fft.fft2((bins[k] - bins[k].mean()) * wb) * _BPB).real
        s, _, _ = phase_cross_correlation(ref, mov, upsample_factor=200, normalization=None)
        dk = 2 * np.array(s, float)
        d[k] = dk if np.abs(dk - d0[k]).max() <= 0.35 else d0[k]
    return d


def assemble_tile(crops, d, pattern, textured, refine_d=True):
    """-> dict arm -> colour -> (CROP, CROP) float32, and the displacement used."""
    crops = [np.asarray(c, float) for c in crops]
    m0 = crops[0].mean()
    crops = [c * (m0 / c.mean()) for c in crops]                  # one flux per member, as the engine does
    if textured and refine_d:
        d = refine(crops, d)
    out = {'a': {}, 'b': {}, 'c': {}}
    for colour in ('green', 'red'):
        st = sites(pattern, colour)
        a = nominal(crops, st)
        g = gradient(a)
        b = nominal(crops, st, d - SEQ, g)
        c = exact(crops, d, st)
        for arm, img in (('a', a), ('b', b), ('c', c)):
            out[arm][colour] = img[P:N - P, P:N - P].astype(np.float32)
    return out, d


# ----------------------------------------------------------------------------------------------- extract

def extract_one(args):
    import rawstack as rs
    stack, gi, g, tiles = args
    tmp = SCR / 'tmp' / ('w%d' % os.getpid())
    out = np.zeros((len(tiles), 4, N, N), np.int16)
    pattern = None
    for k, nm in enumerate(g['files']):
        c, clip, pattern, meta = rs.common.decode(g.get('stack', stack), nm, tmp)
        assert np.abs(c - np.round(c)).max() < 1e-3 and c.max() < 32000 and c.min() > -32000
        for t, (y0, x0) in enumerate(tiles):
            out[t, k] = np.round(c[y0 - P:y0 - P + N, x0 - P:x0 - P + N]).astype(np.int16)
    np.save(SCR / 'crops' / ('g%02d.npy' % gi), out)
    return gi, pattern


def cmd_extract(stack):
    import rawstack as rs
    meta = json.load(open(FUS / 'results' / 'member-tiles.json'))
    tiles = [(int(y), int(x)) for y, x in meta['tiles']]
    assert all(y % 2 == 0 and x % 2 == 0 and y >= P and x >= P for y, x in tiles)
    (SCR / 'crops').mkdir(parents=True, exist_ok=True)
    groups = rs.base_groups(stack)
    jobs = [(stack, i, g, tiles) for i, g in enumerate(groups)]
    with mp.Pool(6) as pool:
        for gi, pattern in pool.imap_unordered(extract_one, jobs):
            print('group', gi, 'pattern', pattern, flush=True)
    json.dump({'pattern': pattern, 'groups': len(groups), 'tiles': tiles, 'kind': meta['kind']}, open(SCR / 'crops' / 'meta.json', 'w'))


# ----------------------------------------------------------------------------------------------- scoring

def power(img):
    w = img[M:M + T, M:M + T]
    return np.abs(np.fft.fft2((w - w.mean()) * HANN)) ** 2 / HSUM


def band_mean(Pw, bands=BANDS):
    return np.array([Pw[(FRT >= lo) & (FRT < hi)].mean() for lo, hi in bands])


_BP = None


def register(ref, mov, up=50):
    global _BP
    from skimage.registration import phase_cross_correlation
    if _BP is None:
        _BP = ((FRT > 0.03) & (FRT < 0.25)).astype(float)
    a = np.fft.ifft2(np.fft.fft2((ref[M:M + T, M:M + T] - ref[M:M + T, M:M + T].mean()) * HANN) * _BP).real
    b = np.fft.ifft2(np.fft.fft2((mov[M:M + T, M:M + T] - mov[M:M + T, M:M + T].mean()) * HANN) * _BP).real
    sh, _, _ = phase_cross_correlation(a, b, upsample_factor=up, normalization=None)
    return float(sh[0]), float(sh[1])


def shift_img(img, dy, dx):
    fy = np.fft.fftfreq(img.shape[0])[:, None]
    fx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (fy * dy + fx * dx))).real


def pair_stats(imgs, pairs, do_reg):
    out = []
    for i, j in pairs:
        a, b = np.asarray(imgs[i], float), np.asarray(imgs[j], float)
        ga = a[M:M + T, M:M + T].mean()
        b = b * (ga / b[M:M + T, M:M + T].mean())
        raw = power(a - b)
        reg, b2, sh = raw, b, (0.0, 0.0)
        if do_reg:
            dy, dx = register(a, b)
            if abs(dy) <= 1.0 and abs(dx) <= 1.0:
                b2 = shift_img(b, dy, dx)
                reg = power(a - b2)
                sh = (dy, dx)
        FA = np.fft.fft2((a[M:M + T, M:M + T] - ga) * HANN)
        FB = np.fft.fft2((b2[M:M + T, M:M + T] - b2[M:M + T, M:M + T].mean()) * HANN)
        out.append(dict(i=i, j=j, level=float(ga), raw=raw, reg=reg, shift=sh, cross=(FA * np.conj(FB)).real / HSUM,
                        auto=0.5 * (np.abs(FA) ** 2 + np.abs(FB) ** 2) / HSUM))
    return out


def fit_flat(samples):
    band = (FRT >= 0.15) & (FRT < 0.45)
    L = np.array([s[0] for s in samples])
    v = np.array([s[1][band].mean() for s in samples])
    A = np.stack([L, np.ones_like(L)], 1)
    w = 1.0 / np.maximum(v, 1e-30)
    coef, *_ = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)
    alpha, beta = float(coef[0]), float(coef[1])
    if alpha <= 0 or beta < 0:
        alpha, beta = float((v * w * L * w).sum() / ((L * w) ** 2).sum()), 0.0
    shape = sum(s[1] / (alpha * s[0] + beta) for s in samples) / len(samples)
    return alpha, beta, shape


def score_arm(planes, tex, flat, pairs, select=None):
    """planes[g][tile] (CROP, CROP). -> dict of readings. select: name -> function(i, j) -> bool."""
    F = {t: pair_stats([planes[g][t] for g in range(len(planes))], pairs, False) for t in flat}
    X = {t: pair_stats([planes[g][t] for g in range(len(planes))], pairs, True) for t in tex}
    fit, half = {}, {}
    for n, ij in enumerate(pairs):
        fit[ij] = fit_flat([(F[t][n]['level'], F[t][n]['raw']) for t in flat])
        half[ij] = fit_flat([(F[t][n]['level'], F[t][n]['raw']) for t in flat[0::2]])
    num = sum(band_mean(F[t][n]['raw']) for t in flat[1::2] for n in range(len(pairs)))
    den = sum((half[ij][0] * F[t][n]['level'] + half[ij][1]) * band_mean(half[ij][2]) for t in flat[1::2] for n, ij in enumerate(pairs))
    res = {'flat_control': (num / den).tolist(), 'classes': {}}
    lev = [X[t][n]['level'] for t in tex for n in range(len(pairs))]
    res['textured_level_median'] = float(np.median(lev))
    res['flat_level_range'] = [float(min(F[t][0]['level'] for t in flat)), float(max(F[t][0]['level'] for t in flat))]
    # the flat tiles' noise power per ring at the textured tiles' median level, mean over pairs (for arm ratios)
    Lm = res['textured_level_median']
    res['flat_noise_at_median_level'] = np.mean([(fit[ij][0] * Lm + fit[ij][1]) * band_mean(fit[ij][2]) for ij in pairs], 0).tolist()
    select = select or {}
    select = dict({'all pairs': lambda i, j: True}, **select)
    for name, sel in select.items():
        ns = [n for n, (i, j) in enumerate(pairs) if sel(i, j)]
        if not ns:
            continue
        pred = sum((fit[pairs[n]][0] * X[t][n]['level'] + fit[pairs[n]][1]) * band_mean(fit[pairs[n]][2]) for t in tex for n in ns)
        raw = sum(band_mean(X[t][n]['raw']) for t in tex for n in ns) / pred
        reg = sum(band_mean(X[t][n]['reg']) for t in tex for n in ns) / pred
        sig = sum(band_mean(X[t][n]['cross']) for t in tex for n in ns)
        sh = np.array([X[t][n]['shift'] for t in tex for n in ns])
        res['classes'][name] = dict(pairs=len(ns), as_placed=raw.tolist(), registered=reg.tolist(), cross_power_sum=sig.tolist(),
                                    signal_over_one_plane_noise=(sig / (pred / 2)).tolist(), shift_rms=float(np.sqrt((sh ** 2).sum(1).mean())))
    return res


def fmt(v, f='%.2f'):
    return ' / '.join(f % x for x in v)


# ----------------------------------------------------------------------------------------------- real data

def load_positions():
    d = json.load(open(HERE / 'results-memberstack-stillD.json'))
    out = []
    for g in d['groups']:
        out.append(np.vstack([[0, 0], [m['median'] for m in g['members']]]))
    return out


def assemble_group(gi):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    crops = np.load(SCR / 'crops' / ('g%02d.npy' % gi))
    d0 = load_positions()[gi]
    nt = crops.shape[0]
    res = {arm: {c: np.zeros((nt, CROP, CROP), np.float32) for c in ('green', 'red')} for arm in 'abc'}
    ds = np.zeros((nt, 4, 2))
    for t in range(nt):
        out, d = assemble_tile(crops[t], d0, meta['pattern'], meta['kind'][t] == 'textured')
        ds[t] = d
        for arm in 'abc':
            for c in ('green', 'red'):
                res[arm][c][t] = out[arm][c]
    (SCR / 'planes').mkdir(parents=True, exist_ok=True)
    for arm in 'abc':
        for c in ('green', 'red'):
            np.save(SCR / 'planes' / ('g%02d-%s-%s.npy' % (gi, arm, c)), res[arm][c])
    np.save(SCR / 'planes' / ('g%02d-d.npy' % gi), ds)
    return gi


def cmd_assemble(workers):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    t0 = time.time()
    with mp.Pool(workers) as pool:
        for gi in pool.imap_unordered(assemble_group, range(meta['groups'])):
            print('assembled group', gi, '%.0f s' % (time.time() - t0), flush=True)


def predicted_noise(d, pattern):
    """The estimator's own noise power over the nominal assembly's, per ring, for member positions d."""
    out = {}
    z = [np.zeros((N, N)) + 100.0] * 4
    for colour in ('green', 'red'):
        _, nm = exact(z, d, sites(pattern, colour), noise_map=True)
        out[colour] = [float(nm[(FRN >= lo) & (FRN < hi)].mean()) for lo, hi in BANDS]
    return out


def bound(d, pattern, colour):
    """memberbound.py's figure: all four aliases free, no prior."""
    st = sites(pattern, colour)
    al = np.array(ALIAS, float)

    def g(dd):
        pos = np.array([np.array(c, float) + dd[k] for k in range(4) for c in st])
        B = np.exp(1j * np.pi * pos @ al.T) / 4
        Mx = B.conj().T @ B
        if np.linalg.cond(Mx) > 1e9:
            return float('inf')
        return float(np.real(np.diag(np.linalg.inv(Mx))).mean())
    return g(d) / g(SEQ)


def score_one(args):
    arm, colour, blocks, tex, flat, worst = args
    ng = max(b[-1] for b in blocks) + 1
    planes = [np.load(SCR / 'planes' / ('g%02d-%s-%s.npy' % (g, arm, colour)), mmap_mode='r') for g in range(ng)]
    pairs = [(i, j) for b in blocks for n, i in enumerate(b) for j in b[n + 1:]]
    sel = {
        'both groups near nominal (worst member under 0.25 photosite)': lambda i, j: worst[i] < 0.25 and worst[j] < 0.25,
        'both between 0.25 and 0.5': lambda i, j: 0.25 <= worst[i] < 0.5 and 0.25 <= worst[j] < 0.5,
        'both under 0.5': lambda i, j: worst[i] < 0.5 and worst[j] < 0.5,
        'at least one group with a member over 0.5': lambda i, j: worst[i] >= 0.5 or worst[j] >= 0.5,
        'groups 0-9 (furnace off)': lambda i, j: j <= 9,
        'groups 10-19 (furnace on)': lambda i, j: 10 <= i and j <= 19,
        'groups 20-29 (furnace on)': lambda i, j: 20 <= i,
    }
    return arm, colour, score_arm(planes, tex, flat, pairs, sel)


def cmd_score(out):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat']
    pos = load_positions()
    worst = [float(np.abs(p - SEQ).max()) for p in pos]
    blocks = [list(range(0, 10)), list(range(10, 20)), list(range(20, 30))]
    jobs = [(arm, colour, blocks, tex, flat, worst) for colour in ('green', 'red') for arm in 'abc']
    res = {'bands': BANDS, 'worst_member_residual': worst, 'arms': {}}
    with mp.Pool(6) as pool:
        for arm, colour, r in pool.imap_unordered(score_one, jobs):
            res['arms'][arm + '-' + colour] = r
            print('scored', arm, colour, flush=True)
    # the estimator's predicted noise against the measured flat-tile noise, (c) over (a)
    pred = {'green': [], 'red': []}
    bnd = {'green': [], 'red': []}
    for p in pos:
        pn = predicted_noise(p, meta['pattern'])
        for c in pred:
            pred[c].append(pn[c])
            bnd[c].append(bound(p, meta['pattern'], c))
    res['predicted_noise_c_over_a'] = {c: np.mean(pred[c], 0).tolist() for c in pred}
    res['memberbound'] = {c: {'median': float(np.median(bnd[c])), 'mean_finite': float(np.mean([b for b in bnd[c] if np.isfinite(b)])), 'max': float(np.max(bnd[c]))} for c in bnd}
    for colour in ('green', 'red'):
        a, c = res['arms']['a-' + colour], res['arms']['c-' + colour]
        res.setdefault('measured_flat_noise_c_over_a', {})[colour] = (np.array(c['flat_noise_at_median_level']) / np.array(a['flat_noise_at_median_level'])).tolist()
        b = res['arms']['b-' + colour]
        res.setdefault('measured_flat_noise_b_over_a', {})[colour] = (np.array(b['flat_noise_at_median_level']) / np.array(a['flat_noise_at_median_level'])).tolist()
    json.dump(res, open(out, 'w'), indent=1)
    report(res)


def report(res):
    for colour in ('green', 'red'):
        print('==', colour, ' rings', BANDS)
        for arm, name in (('a', 'nominal'), ('b', 'first order (emulated)'), ('c', 'exact')):
            r = res['arms'][arm + '-' + colour]
            print(' (%s) %-22s flat control %s; textured level %.0f DN' % (arm, name, fmt(r['flat_control']), r['textured_level_median']))
            for cname, cl in r['classes'].items():
                print('     %-62s n %3d  as placed %s   registered %s   shift %.3f px' % (cname, cl['pairs'], fmt(cl['as_placed']), fmt(cl['registered']), cl['shift_rms']))
        a, b, c = (res['arms'][x + '-' + colour]['classes']['all pairs'] for x in 'abc')
        print('  delivered signal (cross power of two groups), (c) over (a): %s ; (b) over (a): %s' % (
            fmt(np.array(c['cross_power_sum']) / np.array(a['cross_power_sum']), '%.3f'), fmt(np.array(b['cross_power_sum']) / np.array(a['cross_power_sum']), '%.3f')))
        print('  flat-tile noise, (c) over (a): measured %s ; the estimator predicts %s ; memberbound median %.3f' % (
            fmt(res['measured_flat_noise_c_over_a'][colour], '%.3f'), fmt(res['predicted_noise_c_over_a'][colour], '%.3f'), res['memberbound'][colour]['median']))
        print('  flat-tile noise, (b) over (a): measured %s' % fmt(res['measured_flat_noise_b_over_a'][colour], '%.3f'))
        print('  signal over one plane noise, all pairs: (a) %s  (c) %s' % (fmt(a['signal_over_one_plane_noise'], '%.0f'), fmt(c['signal_over_one_plane_noise'], '%.0f')))


# ----------------------------------------------------------------------------------------------- the plant

def plant_members(truth, d, pattern, rng, noise=True):
    """truth: dict colour -> (N, N) periodic, band-limited picture in DN. -> four CFA crops sampled at d."""
    crops = [np.zeros((N, N)) for _ in range(4)]
    for colour, img in truth.items():
        F = np.fft.fft2(img)
        for k in range(4):
            sh = np.fft.ifft2(F * np.exp(2j * np.pi * (FYN * d[k, 0] + FXN * d[k, 1]))).real      # img(p + d_k)
            for cy, cx in sites(pattern, colour):
                crops[k][cy::2, cx::2] = sh[cy::2, cx::2]
    if noise:
        for k in range(4):
            var = GAIN * np.maximum(crops[k], 0) + (READ * GAIN) ** 2
            crops[k] = crops[k] + rng.standard_normal((N, N)) * np.sqrt(var)
    return crops


def cmd_plant(out):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    pattern = meta['pattern']
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:6]
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat'][:12]
    pos = load_positions()[:10]
    rng = np.random.default_rng(7)
    g0 = np.load(SCR / 'crops' / 'g00.npy')
    w = taper(np.arange(N))[:, None] * taper(np.arange(N))[None, :]
    lp = np.clip((0.44 - FRN) / 0.04, 0, 1)                         # the optics' band: nothing above 0.44
    truths = []
    for t in tex + flat:
        crops = [np.asarray(c, float) for c in g0[t]]
        tr = {}
        for colour in ('green', 'red', 'blue'):
            img = nominal(crops, sites(pattern, colour))
            mu = img[P:N - P, P:N - P].mean()
            if t in flat:
                tr[colour] = np.full((N, N), max(mu, 5.0))
            else:
                tr[colour] = mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
        truths.append(tr)
    nt = len(truths)
    kinds = ['textured'] * len(tex) + ['flat'] * len(flat)
    arms = {'a': 'nominal', 'b': 'first order (emulated)', 'c': 'exact, true positions', 'e': 'exact, positions re-measured on the tile'}
    planes = {arm: {c: [np.zeros((nt, CROP, CROP), np.float32) for _ in pos] for c in ('green', 'red')} for arm in arms}
    derr = []
    for g, d in enumerate(pos):
        for t in range(nt):
            crops = plant_members(truths[t], d, pattern, rng)
            o, _ = assemble_tile(crops, d, pattern, kinds[t] == 'textured', refine_d=False)
            for arm in 'abc':
                for c in ('green', 'red'):
                    planes[arm][c][g][t] = o[arm][c]
            o2, d2 = assemble_tile(crops, d, pattern, kinds[t] == 'textured', refine_d=True)
            if kinds[t] == 'textured':
                derr.append(d2[1:] - d[1:])
            for c in ('green', 'red'):
                planes['e'][c][g][t] = o2['c'][c]
        print('planted group', g, flush=True)
    derr = np.array(derr)
    res = {'arms': {}, 'position_error_rms_y_x': [float(np.sqrt((derr[..., 0] ** 2).mean())), float(np.sqrt((derr[..., 1] ** 2).mean()))],
           'position_error_max': float(np.abs(derr).max())}
    ti = list(range(len(tex)))
    fi = list(range(len(tex), nt))
    pairs = [(i, j) for i in range(len(pos)) for j in range(i + 1, len(pos))]
    for arm in arms:
        for c in ('green', 'red'):
            res['arms'][arm + '-' + c] = score_arm(planes[arm][c], ti, fi, pairs)
    # same group against itself, and a noise-free plant against the truth
    same = power(np.asarray(planes['c']['green'][0][0], float) - np.asarray(planes['c']['green'][0][0], float)).max()
    res['same_group_against_itself_max_power'] = float(same)
    clean = plant_members(truths[0], pos[5], pattern, rng, noise=False)
    oc, _ = assemble_tile(clean, pos[5], pattern, True, refine_d=False)
    tr = {c: truths[0][c][P:N - P, P:N - P] for c in ('green', 'red')}
    res['noise_free_error_over_signal'] = {}
    for arm in 'abc':
        for c in ('green', 'red'):
            e = band_mean(power(oc[arm][c] - tr[c])) / band_mean(power(tr[c]))
            res['noise_free_error_over_signal'][arm + '-' + c] = e.tolist()
    # noise gain: flat tiles' pair noise of (c) over (a) against the estimator's prediction and the bound
    pred = {'green': [], 'red': []}
    bnd = {'green': [], 'red': []}
    for p in pos:
        pn = predicted_noise(p, pattern)
        for c in pred:
            pred[c].append(pn[c])
            bnd[c].append(bound(p, pattern, c))
    res['predicted_noise_c_over_a'] = {c: np.mean(pred[c], 0).tolist() for c in pred}
    res['memberbound_mean'] = {c: float(np.mean(bnd[c])) for c in bnd}
    json.dump(res, open(out, 'w'), indent=1)
    print('plant: positions re-measured on the tile, error rms y %.3f x %.3f photosite (max %.3f)' % (*res['position_error_rms_y_x'], res['position_error_max']))
    print('plant: the same group against itself, largest difference power', res['same_group_against_itself_max_power'])
    for c in ('green', 'red'):
        print('==', c)
        for arm, name in arms.items():
            r = res['arms'][arm + '-' + c]
            cl = r['classes']['all pairs']
            print(' (%s) %-42s flat control %s   as placed %s   registered %s' % (arm, name, fmt(r['flat_control']), fmt(cl['as_placed']), fmt(cl['registered'])))
        for arm in 'abc':
            print('   noise-free plant, error power over signal power, (%s): %s' % (arm, fmt(res['noise_free_error_over_signal'][arm + '-' + c], '%.2e')))
        a, cc = res['arms']['a-' + c], res['arms']['c-' + c]
        print('   flat noise (c) over (a): measured %s ; predicted %s ; bound (mean over groups) %.3f' % (
            fmt(np.array(cc['flat_noise_at_median_level']) / np.array(a['flat_noise_at_median_level']), '%.3f'), fmt(res['predicted_noise_c_over_a'][c], '%.3f'), res['memberbound_mean'][c]))
        print('   delivered signal (c) over (a): %s' % fmt(np.array(cc['classes']['all pairs']['cross_power_sum']) / np.array(a['classes']['all pairs']['cross_power_sum']), '%.3f'))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'extract':
        cmd_extract(sys.argv[2])
    elif cmd == 'plant':
        cmd_plant(sys.argv[2])
    elif cmd == 'assemble':
        cmd_assemble(int(dict(zip(sys.argv[2::2], sys.argv[3::2])).get('--workers', 6)))
    elif cmd == 'score':
        cmd_score(sys.argv[2])
