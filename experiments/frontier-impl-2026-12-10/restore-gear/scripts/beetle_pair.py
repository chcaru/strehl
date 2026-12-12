"""Lane restore-gear, second subject: the exposure pair (3.2 s against 1 s) and the four-shot gate on the harlequin
beetle (rig night 3), with lane pair's instrument (`pair/scripts/masters.py`, imported unchanged but for its scratch
path).

  python beetle_pair.py select              tiles, once, on the mean of the four default renders under today's gate
  python beetle_pair.py measure <out.json>  controls first, then every comparison below

Renders (C:/strehl-scratch/impl/restore-gear/out/<tag>/master.tiff): n<i>-A today's gate, n<i>-C windows-first,
n<i>-Aoff / -Coff the same with the restoration off; i = 1, 3 (1 s) and 2, 4 (3.2 s). All four captures share one
plan (f/8, ISO 100, 32 planes at step 9, 62 599-62 878).

Tiles: 256 px on n1-A's grid, chosen before any ratio is read, on the four default renders under today's gate (arm A
= n1, n3; arm B = n2, n4): subject = level over 0.08 of the 99th percentile; dark = darkest third; smooth = lowest
third of the cross power of arm A's mean with arm B's mean in 0.15-0.35 cycles/px over level squared (noise-free in
expectation and favouring neither arm); lit texture = the top tenth of it. Smooth is the flat-ROI class.

Measures (masters.py): an arm is two captures of one plan. Noise N_B / N_A (half the repeat-difference power), detail
amplitude sqrt(C_B / C_A) (cross power), detail over noise; median over the class's tiles, 95 % bootstrap. Rings 0.05-
0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px.

Controls, run first (each must respond as designed before any comparison is read):
  1. noise plant: white noise added to one capture of arm A: N must rise by half the added power, C must not move;
  2. blur plant: a [1 2 1] blur on both captures of arm A: C must read the squared transfer;
  3. the flat-ROI control: every comparison is also read on the smooth (flat) tiles, where the restoration's noise gate
     keeps it closed and a detail ratio away from 1 means the instrument reads something other than detail;
  4. the null: arm (n1, n2) against arm (n3, n4), each mixing one 1 s and one 3.2 s capture, so its expectation is 1;
     it holds the session order, focus repeatability and drift between repeats, not the exposure.

The blind unsharp mask matched in noise: H = 1 + k (1 - exp(-2 pi^2 f^2)) (Gaussian sigma 1 px), applied to both
captures of an arm in the Fourier domain, k found by bisection so that the masked arm's ring-3 noise power on textured
tiles equals a target. Two uses:
  - the exposure pair at equal noise: the 3.2 s arm masked until its noise equals the 1 s arm's; detail of the masked
    3.2 s arm over the 1 s arm's. Over 1: at equal noise the longer exposure carries more detail;
  - the restoration against a plain mask: an arm restored over the same captures unrestored, against the unrestored arm
    masked to the restored arm's noise. "Detail over the matched mask" over 1: the restoration adds more detail than a
    plain sharpen at the same noise cost. How it can be fooled: the restoration's noise gate keeps its lift off
    noise-like places, a plain mask has none, so part of a margin may be the gate; cross power counts a deterministic
    halo both captures share as detail.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'pair' / 'scripts'))
import masters as M  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/restore-gear')
M.SCR = SCR
M.OUT = SCR / 'out'
M.TIL = SCR / 'tiles-n3'
SEL = ('n1-A', 'n3-A', 'n2-A', 'n4-A')
REF = 'n1-A'


def select():
    ref_img = M.load(REF)
    h, w = ref_img.shape[:2]
    pts = M.grid(h, w)
    acc = {}
    for i, t in enumerate(SEL):
        g = M.geometry(t, REF)
        img = M.load(t)
        k = np.array(g['scale'], np.float32)
        slot = 0 if i < 2 else 1
        for y, x in pts:
            c = M.cut(img, g, y, x)
            if c is None:
                continue
            e = acc.setdefault((y, x), [np.zeros((M.T, M.T, 3), np.float32), np.zeros((M.T, M.T, 3), np.float32), 0])
            e[slot] += c / k
            e[2] += 1
        print('geometry', t, {k2: g[k2] for k2 in ('n', 'of', 'rms', 'scale')}, flush=True)
        del img
    ring = (M.FR >= 0.15) & (M.FR < 0.35)
    rows = []
    for (y, x), e in acc.items():
        if e[2] != len(SEL):
            continue
        a = (e[0] / 2).mean(2)
        b = (e[1] / 2).mean(2)
        lvl = float((e[0].mean() + e[1].mean()) / 4)
        Fa = np.fft.fft2((a - a.mean()) * M.HANN)
        Fb = np.fft.fft2((b - b.mean()) * M.HANN)
        rows.append(dict(y=y, x=x, level=lvl,
                         texture=float((Fa[ring] * np.conj(Fb[ring])).real.sum() / max(lvl, 1e-9) ** 2)))
    lv = np.array([r['level'] for r in rows])
    top = np.percentile(lv, 99)
    subj = [r for r in rows if r['level'] > M.GROUND_FRAC * top]
    sl = np.array([r['level'] for r in subj])
    st = np.array([r['texture'] for r in subj])
    l33 = np.percentile(sl, 33.3)
    t33, t90 = np.percentile(st, [33.3, 90.0])
    for r in subj:
        r['dark'] = bool(r['level'] <= l33)
        r['smooth'] = bool(r['texture'] <= t33)
        r['lit_texture'] = bool(r['texture'] >= t90)
    meta = dict(ref=REF, chosen_on=list(SEL), ground_frac=M.GROUND_FRAC, top_level=float(top), tiles_total=len(rows),
                subject=len(subj), dark=int(sum(r['dark'] for r in subj)), smooth=int(sum(r['smooth'] for r in subj)),
                lit_texture=int(sum(r['lit_texture'] for r in subj)),
                thresholds=dict(level33=float(l33), texture33=float(t33), texture90=float(t90)))
    M.TIL.mkdir(parents=True, exist_ok=True)
    (M.TIL / 'tiles.json').write_text(json.dumps(dict(meta=meta, tiles=subj), indent=0))
    print(json.dumps(meta, indent=1))


def classes():
    sel = json.loads((M.TIL / 'tiles.json').read_text())
    t = sel['tiles']
    return {c: np.array([r[c] for r in t]) for c in ('dark', 'smooth', 'lit_texture')}


def plants(res, cls, A):
    a1, a2 = A
    F1, l1 = M.spectra(a1)
    F2, l2 = M.spectra(a2)
    N0, C0, _, _ = M.pair_terms(a1, a2)
    rng = np.random.default_rng(7)
    arr = np.load(M.TIL / ('%s.npy' % a2), mmap_mode='r')
    sig = float(np.median(np.sqrt(M.chsum(N0)[cls['smooth'], 2] / (3 * (M.HANN ** 2).sum() * M.MASKS[2].sum()))))
    Fn = np.empty_like(F2)
    Pn = np.zeros((F2.shape[0], 3, len(M.RINGS)))
    for i in range(F2.shape[0]):
        for c in range(3):
            t = np.asarray(arr[i, :, :, c], np.float64)
            n = rng.normal(0, sig, t.shape)
            Fn[i, c] = np.fft.fft2((t + n - (t + n).mean()) * M.HANN)
            Pn[i, c] = [(np.abs(np.fft.fft2((n - n.mean()) * M.HANN)[m]) ** 2).sum() for m in M.MASKS]
    N1, C1, _, _ = M.pair_terms(a1, a2, F2=(Fn, l2))
    exp_N = (M.chsum(N0) + 0.5 * M.chsum(Pn)) / M.chsum(N0)
    r = {}
    for cname in ('smooth', 'lit_texture'):
        m = cls[cname]
        r['noise_plant_' + cname] = dict(
            noise_read=[M.stat(M.chsum(N1)[m, k] / M.chsum(N0)[m, k]) for k in range(len(M.RINGS))],
            noise_expected=[float(np.median(exp_N[m, k])) for k in range(len(M.RINGS))],
            cross_read=[M.stat(M.chsum(C1)[m, k] / M.chsum(C0)[m, k]) for k in range(len(M.RINGS))])
    H = (0.5 + 0.5 * np.cos(2 * np.pi * M.FY)) * (0.5 + 0.5 * np.cos(2 * np.pi * M.FX))
    N2, C2, _, _ = M.pair_terms(a1, a2, F1=(F1 * H, l1), F2=(F2 * H, l2))
    m = cls['lit_texture']
    r['blur_plant_lit_texture'] = dict(
        cross_read=[M.stat(M.chsum(C2)[m, k] / M.chsum(C0)[m, k]) for k in range(len(M.RINGS))],
        expected_H2=[float(np.mean(H[mm] ** 2)) for mm in M.MASKS])
    res['plants'] = r
    print('Control 1, noise plant on %s (sigma %.3g):' % (a2, sig))
    for cname in ('smooth', 'lit_texture'):
        x = r['noise_plant_' + cname]
        print('  %-11s noise read %s | expected %s | cross read %s' % (
            cname, ' '.join('%.3f' % s[0] for s in x['noise_read']), ' '.join('%.3f' % v for v in x['noise_expected']),
            ' '.join('%.3f' % s[0] for s in x['cross_read'])))
    x = r['blur_plant_lit_texture']
    print('Control 2, [1 2 1] blur on both, lit texture: cross read %s | |H|^2 mean %s' % (
        ' '.join('%.3f' % s[0] for s in x['cross_read']), ' '.join('%.3f' % v for v in x['expected_H2'])))


Hg = np.exp(-2 * np.pi ** 2 * M.FR ** 2)


def masked_terms(A, k):
    a1, a2 = A
    F1, l1 = M.spectra(a1)
    F2, l2 = M.spectra(a2)
    H = (1 + k * (1 - Hg)).astype(np.complex64)
    N, C, _, _ = M.pair_terms(a1, a2, F1=(F1 * H, l1), F2=(F2 * H, l2))
    return N, C


def ring_med(x, ref, m, r, amp=False):
    v = M.chsum(x)[m, r] / np.clip(M.chsum(ref)[m, r], 1e-30, None)
    return float(np.median(np.sqrt(np.clip(v, 0, None)) if amp else v))


def match_k(A, target_noise_over, NAref, tex):
    """k such that the masked arm A's ring-3 noise on textured tiles over NAref equals target."""
    lo, hi = 0.0, 6.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        N, _ = masked_terms(A, mid)
        if ring_med(N, NAref, tex, 2) < target_noise_over:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def exposure_at_equal_noise(name, A, B, cls, res):
    """B (the cleaner arm) masked until its ring-3 noise on textured tiles equals A's; detail of masked B over A."""
    tex = cls['lit_texture']
    NA, CA, _, _ = M.pair_terms(*A)
    NB, CB, _, _ = M.pair_terms(*B)
    target = ring_med(NA, NB, tex, 2)  # A's noise over B's, ring 3
    k = match_k(B, target, NB, tex)
    NU, CU = masked_terms(B, k)
    rows = []
    for r in range(len(M.RINGS)):
        rows.append(dict(noise=ring_med(NU, NA, tex, r), detail=ring_med(CU, CA, tex, r, amp=True),
                         noise_smooth=ring_med(NU, NA, cls['smooth'], r),
                         detail_smooth=ring_med(CU, CA, cls['smooth'], r, amp=True)))
    res[name] = dict(A=list(A), B=list(B), k=k, rings=rows)
    print('%s: %s masked (k %.3f) to %s\'s noise, over %s, textured tiles (flat tiles in brackets)' % (
        name, '+'.join(B), k, '+'.join(A), '+'.join(A)))
    for r, row in enumerate(rows):
        print('  ring %d: noise %.3f, detail %.3f  [flat: noise %.3f, detail %.3f]' % (
            r + 1, row['noise'], row['detail'], row['noise_smooth'], row['detail_smooth']))


def restoration_vs_mask(name, U, R, cls, res):
    """R restored, U the same captures unrestored: R over U against U masked to R's ring-3 noise on texture."""
    tex = cls['lit_texture']
    NU, CU, _, _ = M.pair_terms(*U)
    NR, CR, _, _ = M.pair_terms(*R)
    target = ring_med(NR, NU, tex, 2)
    k = match_k(U, target, NU, tex)
    NM, CM = masked_terms(U, k)
    rows = []
    for r in range(len(M.RINGS)):
        d = ring_med(CR, CU, tex, r, amp=True)
        dm = ring_med(CM, CU, tex, r, amp=True)
        rows.append(dict(noise=ring_med(NR, NU, tex, r), detail=d, mask_noise=ring_med(NM, NU, tex, r),
                         mask_detail=dm, over_mask=d / dm,
                         flat_noise=ring_med(NR, NU, cls['smooth'], r),
                         flat_detail=ring_med(CR, CU, cls['smooth'], r, amp=True)))
    res[name] = dict(U=list(U), R=list(R), k=k, rings=rows)
    print('%s: %s over %s, textured tiles; matched mask k %.3f (flat tiles in brackets)' % (
        name, '+'.join(R), '+'.join(U), k))
    for r, row in enumerate(rows):
        print('  ring %d: detail %.3f noise %.3f | mask detail %.3f noise %.3f | over the mask %.3f  '
              '[flat: detail %.3f noise %.3f]' % (r + 1, row['detail'], row['noise'], row['mask_detail'],
                                                  row['mask_noise'], row['over_mask'], row['flat_detail'],
                                                  row['flat_noise']))


def cap_terms(X, r1, r2, H=None):
    """Capture X against the two captures of the other pair (independent noise): its signal power S = C(X,r1)
    C(X,r2) / C(r1,r2) and own noise N = O_X - S, per tile and ring (channel sums), optionally after a filter H."""
    FX = None
    if H is not None:
        F, lv = M.spectra(X)
        FX = (F * H, lv)
    _, C1, OX, _ = M.pair_terms(X, r1, F1=FX)
    _, C2, _, _ = M.pair_terms(X, r2, F1=FX)
    _, C12, _, _ = M.pair_terms(r1, r2)
    c12 = M.chsum(C12)
    S = M.chsum(C1) * M.chsum(C2) / np.where(np.abs(c12) > 0, c12, np.nan)
    return S, M.chsum(OX) - S


def capture_pair(name, A, B, refs, cls, res):
    """One 1 s capture A against one 3.2 s capture B, each measured against the other pair's two captures: noise
    N_B / N_A on dark and smooth tiles, detail sqrt(S_B / S_A) on textured and (flat control) smooth tiles, and B masked
    to A's ring-3 noise on texture (detail at equal noise)."""
    SA, NA = cap_terms(A, *refs)
    SB, NB = cap_terms(B, *refs)
    tex, flat, dark = cls['lit_texture'], cls['smooth'], cls['dark']

    def med(x, m, r):
        v = x[m, r]
        return M.stat(v[np.isfinite(v)])

    amp = lambda s, a: np.sqrt(np.clip(s / a, 0, None))  # noqa: E731
    rows = []
    for r in range(len(M.RINGS)):
        rows.append(dict(noise_dark=med(NB / NA, dark, r), noise_smooth=med(NB / NA, flat, r),
                         detail_texture=med(amp(SB, SA), tex, r), detail_flat=med(amp(SB, SA), flat, r)))
    ok = np.isfinite(NB[tex, 2] / NA[tex, 2])
    lo, hi = 0.0, 6.0
    for _ in range(25):
        mid = 0.5 * (lo + hi)
        _, NK = cap_terms(B, *refs, H=(1 + mid * (1 - Hg)).astype(np.complex64))
        if np.median((NK[tex, 2] / NA[tex, 2])[ok]) < 1.0:
            lo = mid
        else:
            hi = mid
    k = 0.5 * (lo + hi)
    SK, NK = cap_terms(B, *refs, H=(1 + k * (1 - Hg)).astype(np.complex64))
    eq = [dict(noise=med(NK / NA, tex, r), detail=med(amp(SK, SA), tex, r)) for r in range(len(M.RINGS))]
    res[name] = dict(A=A, B=B, refs=list(refs), rings=rows, equal_noise=dict(k=k, rings=eq))
    print('%s: %s (3.2 s) over %s (1 s), each against %s' % (name, B, A, '+'.join(refs)))
    for r, row in enumerate(rows):
        print('  ring %d: noise dark %s smooth %s | detail texture %s, flat %s' % (
            r + 1, M.fmt(row['noise_dark']), M.fmt(row['noise_smooth']), M.fmt(row['detail_texture']),
            M.fmt(row['detail_flat'])))
    print('  at equal noise (%s masked, k %.3f): detail %s' % (B, k, '  '.join(M.fmt(e['detail']) for e in eq)))


def measure(out):
    cls = classes()
    tags = [t for t in ('n1-A', 'n2-A', 'n3-A', 'n4-A', 'n1-C', 'n2-C', 'n3-C', 'n4-C',
                        'n1-Aoff', 'n2-Aoff', 'n3-Aoff', 'n4-Aoff', 'n1-Coff', 'n2-Coff', 'n3-Coff', 'n4-Coff')
            if (M.OUT / t / 'master.tiff').exists()]
    M.extract(tags)
    print('tiles: %s' % {k: int(v.sum()) for k, v in cls.items()})
    res = {'tags': tags, 'classes': {k: int(v.sum()) for k, v in cls.items()}}
    plants(res, cls, ('n1-A', 'n3-A'))
    print()
    print('Control 4, the null: arm (n1, n2) against arm (n3, n4), each one 1 s and one 3.2 s capture')
    for g in ('A', 'C'):
        if all('n%d-%s' % (i, g) in tags for i in (1, 2, 3, 4)):
            M.arm_compare('null-' + g, ('n1-' + g, 'n2-' + g), ('n3-' + g, 'n4-' + g), cls, res)
    print()
    for g in ('A', 'C', 'Aoff', 'Coff'):
        A = ('n1-' + g, 'n3-' + g)
        B = ('n2-' + g, 'n4-' + g)
        if not all(t in tags for t in A + B):
            continue
        print('The exposure pair, %s: 3.2 s (n2, n4) over 1 s (n1, n3)' % g)
        M.arm_compare('pair-' + g, A, B, cls, res)
        exposure_at_equal_noise('equal-noise-' + g, A, B, cls, res)
        print(' each pair alone (its repeatability):')
        capture_pair('pair12-' + g, 'n1-' + g, 'n2-' + g, ('n3-' + g, 'n4-' + g), cls, res)
        capture_pair('pair34-' + g, 'n3-' + g, 'n4-' + g, ('n1-' + g, 'n2-' + g), cls, res)
        print()
        M._F.clear()
        M._SH.clear()
    for arm, ids in (('1s', (1, 3)), ('3.2s', (2, 4))):
        print('The four-shot gate, %s arm: windows-first (C) over today (A)' % arm)
        for suf in ('', 'off'):
            A = tuple('n%d-A%s' % (i, suf) for i in ids)
            C = tuple('n%d-C%s' % (i, suf) for i in ids)
            if all(t in tags for t in A + C):
                print(' restoration %s' % ('as rendered' if not suf else 'off'))
                M.arm_compare('gate-%s%s' % (arm, suf), A, C, cls, res)
        print()
        M._F.clear()
        M._SH.clear()
    for arm, ids in (('1s', (1, 3)), ('3.2s', (2, 4))):
        for g in ('A', 'C'):
            U = tuple('n%d-%soff' % (i, g) for i in ids)
            R = tuple('n%d-%s' % (i, g) for i in ids)
            if all(t in tags for t in U + R):
                restoration_vs_mask('restore-%s-%s' % (arm, g), U, R, cls, res)
        print()
        M._F.clear()
        M._SH.clear()
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'select':
        select()
    else:
        measure(sys.argv[2])
