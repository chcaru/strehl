"""qf-veilseam: planted stacks folded by an engine-like Python fold, today's operators against the seam rule.

    python -I plant.py <plant> <out.txt> [arm ...]

The fold (a model of crates/strehl-core/src/pyramid.rs's default path, one luma plane, plane px):
  the engine's operators (seam_lib 'eng'), 7 bands; per band the energy smooth5(L^2) (binomial, borders
  replicate); pooled evidence ev_k = e_k / v_k + 2 REDUCE(ev_{k-1}), eff = v_k ev_k / levels(k); floor = 2 v_k;
  r = (eff - floor) / floor / 64; w = r^p(k), p = 8, 8, 8, 8, 7.84, 5.6, 4 (finest to coarsest), 0 where
  eff <= floor; num += w L, den += w; the base weighted by the coarsest band's weight REDUCEd once; where den = 0
  the plain mean; output clamped to the frames' per-pixel range (the hull). Left out: the ensemble gate, site
  planes and four-shot, the glint layer, restoration (stated in the record). v_k is the band variance of white
  noise of the planted sigma, measured once through the same operators.

Plants (1024 x 1024 plane px, 32 frames at depths 0, 2, .., 62; defocus Gaussian sigma = 0.4 px per depth unit
from a layer's depth, plus 0.5; the near layer occludes: I = blur(N a) + (1 - blur(a)) blur(F)):
  step     near dark textured surface (0.02) at depth 46 left of x = 512 over a far bright one (0.12) at 14
  nostep   the same depths, both surfaces of mean 0.06 (a depth step with no brightness step)
  ground   a near bright textured object (0.12) at depth 46 left of x = 512 over black ground (0) at 14
  slope    one surface whose depth runs 6..58 across x, brightness a smooth ramp 0.02..0.12, no step
  hair     far bright surface at 14 everywhere; a dark hair 3 px wide at depth 46 along x = 700
Arms:
  today          the fold as above
  window         frames within +-6 depth units of the oracle depth of each cell (its centre) only
  sideK          the seam rule: side-restricted operators from level K, sides from the oracle depth map
  win+sideK      both
  sideK@s        sides from the depth map moved by s px (positive: into the far side); sideK@j4 jittered rows
  forced         (slope only) the rule forced to split at x = 512 although the depth is continuous
  sideK/f        sideK, and cells beside a side change at levels K and coarser select on the finer levels'
                 evidence only (their own band energy left out)
  winbad         the window with a wrong depth (30, between the surfaces) in the near side's 16 px beside the step
  wn             the window on the near side's cells only; the far side selects as today
  nearK          the one-sided rule: only the near side's operators restricted (the far side keeps ordinary ones)
  postK          the post-fold form: today's fold, plus every frame's level-K Gaussian kept by depth; after the
                 fold, near cells within reach of the step take the mean level-K Gaussian of the frames within
                 +-6 of the near depth (full to 128 plane px, ramp to 0 at 192 px), today's finer levels on top.
                 postK@s: the near/far label moved by s px; postK/bad: the near depth wrong (30) within 16 px
"""
import os
import sys
import time

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

N_BANDS = 7
SIZE = 1024
DEPTHS = np.arange(0, 64, 2)
SIGMA_N = 0.0015
P = [8.0, 8.0, 8.0, 8.0, 7.84, 5.6, 4.0]
rng = np.random.default_rng(20261220)


def tex(sigma, seed):
    r = np.random.default_rng(seed).standard_normal((SIZE, SIZE))
    t = ndi.gaussian_filter(r, sigma)
    return t / t.std()


def plant(name):
    x = np.arange(SIZE)[None, :] * np.ones((SIZE, 1))
    if name in ('step', 'nostep', 'ground', 'rim'):
        alpha = (x < 512).astype(np.float64)
        if name == 'rim':
            # the far surface carries a bright rim 20 px wide beside the step and is darker behind the near
            # surface, so the near frames' far side beside the step is darker than the far frames' (as the
            # close-up's eye frames are against the pronotum's own frames there)
            N = 0.02 * (1 + 0.3 * tex(1.5, 1))
            F = np.where(x < 512, 0.06, np.where(x < 532, 0.24, 0.10)) * (1 + 0.4 * tex(2.0, 2))
        elif name == 'step':
            N = 0.02 * (1 + 0.3 * tex(1.5, 1))
            F = 0.12 * (1 + 0.4 * tex(2.0, 2))
        elif name == 'nostep':
            N = 0.06 * (1 + 0.3 * tex(1.5, 1))
            F = 0.06 * (1 + 0.4 * tex(2.0, 2))
        else:
            N = 0.12 * (1 + 0.4 * tex(1.5, 1))
            F = np.zeros((SIZE, SIZE))
        zn, zf = 46.0, 14.0
        zmap = np.where(alpha > 0.5, zn, zf)
        return dict(layers=[(N, alpha, zn)], far=(F, zf), zmap=zmap, side=(alpha < 0.5).astype(np.int8))
    if name == 'hair':
        F = 0.12 * (1 + 0.4 * tex(2.0, 2))
        d = np.abs(x - 700.0)
        alpha = np.clip(2.0 - d, 0, 1)  # 3 px wide with soft ends
        N = np.full((SIZE, SIZE), 0.01)
        zmap = np.where(alpha > 0.5, 46.0, 14.0)
        return dict(layers=[(N, alpha, 46.0)], far=(F, 14.0), zmap=zmap, side=(alpha <= 0.5).astype(np.int8))
    if name == 'slope':
        z = 6 + 52 * x / (SIZE - 1)
        F = (0.02 + 0.10 * x / (SIZE - 1)) * (1 + 0.3 * tex(1.5, 3))
        return dict(layers=[], far=(F, None), zslope=z, zmap=z, side=np.ones((SIZE, SIZE), np.int8))
    raise SystemExit('unknown plant ' + name)


def blur(a, s):
    return ndi.gaussian_filter(a, s, mode='nearest') if s > 0.05 else a.copy()


def frame(pl, zf_, seed):
    F, zfar = pl['far']
    if zfar is None:  # slope: blur varies with depth; slices of 8 depth units, blended
        out = np.zeros((SIZE, SIZE))
        z = pl['zslope']
        wsum = np.zeros((SIZE, SIZE))
        for zc in np.arange(6, 59, 4):
            w = np.clip(1 - np.abs(z - zc) / 4.0, 0, 1)
            out += w * blur(F, 0.5 + 0.4 * abs(zf_ - zc))
            wsum += w
        img = out / np.maximum(wsum, 1e-9)
    else:
        img = blur(F, 0.5 + 0.4 * abs(zf_ - zfar))
        for N, a, z in pl['layers']:
            s = 0.5 + 0.4 * abs(zf_ - z)
            img = blur(N * a, s) + (1 - blur(a, s)) * img
    return img + SIGMA_N * np.random.default_rng(seed).standard_normal(img.shape)


def truth(pl):
    F, _ = pl['far']
    img = F.copy()
    for N, a, _ in pl['layers']:
        img = N * a + (1 - a) * img
    return img


def smooth5(a):
    k = S.KERNEL
    return ndi.correlate1d(ndi.correlate1d(a, k, axis=0, mode='nearest'), k, axis=1, mode='nearest')


_NOISE_VAR = None


def noise_var():
    global _NOISE_VAR
    if _NOISE_VAR is None:
        r = np.random.default_rng(99).standard_normal((SIZE, SIZE))
        lap = S.build(r, N_BANDS, 'eng')
        v = []
        for k in range(N_BANDS):
            m = 8
            a = lap[k][m:-m, m:-m] if lap[k].shape[0] > 4 * m else lap[k]
            v.append(float(a.var()))
        _NOISE_VAR = np.array(v) * SIGMA_N ** 2
    return _NOISE_VAR


def fold(pl, sides=None, K=None, window=None, fine_only=False, zmap=None, win_near_only=False, post=None):
    """post: (K, side0, near_depth, W, R1, R2) for the post-fold arm: every frame's level-K Gaussian is also kept
    by depth (its own bin here); after the fold, near-side cells (side 0 at level K) within R2 level-K cells of a
    far cell take the mean level-K Gaussian of the frames within W of the near depth there (full to R1 cells, a
    linear ramp to 0 at R2), and today's finer levels are collapsed on top."""
    v = noise_var()
    gk_bins = []
    wside = S.side_levels(pl['side'], N_BANDS) if win_near_only else None
    levels = [(2.0 ** (k + 1) - 1) for k in range(N_BANDS)]
    zm = pl['zmap'] if zmap is None else zmap
    zl = [zm[::2 ** k, ::2 ** k] for k in range(N_BANDS + 1)]
    near = None
    if fine_only:
        # cells within two cells of a side change, at levels K and coarser: their own band energy is left out of
        # the pooled evidence (they select on the finer levels' evidence only)
        near = [None] * N_BANDS
        for k in range(K, N_BANDS):
            s = sides[k].astype(np.float64)
            near[k] = (ndi.maximum_filter(s, 5, mode='nearest') != ndi.minimum_filter(s, 5, mode='nearest'))
    num = den = usum = cnt = None
    lo = hi = None
    for i, zf_ in enumerate(DEPTHS):
        img = frame(pl, zf_, 1000 + i)
        lo = img.copy() if lo is None else np.minimum(lo, img)
        hi = img.copy() if hi is None else np.maximum(hi, img)
        lap = S.build(img, N_BANDS, 'eng', sides, K)
        if post is not None:
            gk_bins.append((zf_, S.gauss_levels(img, post[0], 'eng')[post[0]]))
        if num is None:
            num = [np.zeros_like(a) for a in lap]
            den = [np.zeros_like(a) for a in lap]
            usum = [np.zeros_like(a) for a in lap]
            cnt = [np.zeros_like(a) for a in lap]
        ev = None
        w = None
        for k in range(N_BANDS):
            e = smooth5(lap[k] ** 2)
            own = e / v[k]
            if near is not None and near[k] is not None:
                own = np.where(near[k], 0.0, own)
            ev = own if k == 0 else own + 2.0 * S.reduce_eng(ev)
            eff = v[k] * ev / levels[k]
            floor = 2.0 * v[k]
            r = np.maximum(eff - floor, 0) / floor / 64.0
            with np.errstate(divide='ignore'):
                lw = np.where(r > 0, P[k] * np.log(np.maximum(r, 1e-300)), -np.inf)
            w = np.where(r > 0, np.exp(np.clip(lw, -60, 80)), 0.0)
            adm = np.ones_like(w) if window is None else (np.abs(zl[k] - zf_) <= window).astype(np.float64)
            if wside is not None:
                adm = np.where(wside[k] == 1, 1.0, adm)
            w = w * adm
            num[k] += w * lap[k]
            den[k] += w
            usum[k] += adm * lap[k]
            cnt[k] += adm
        wb = S.reduce_eng(w)
        admb = np.ones_like(wb) if window is None else (np.abs(zl[N_BANDS] - zf_) <= window).astype(np.float64)
        if wside is not None:
            admb = np.where(wside[N_BANDS] == 1, 1.0, admb)
        wb = wb * admb
        num[N_BANDS] += wb * lap[N_BANDS]
        den[N_BANDS] += wb
        usum[N_BANDS] += admb * lap[N_BANDS]
        cnt[N_BANDS] += admb
    out = []
    for k in range(N_BANDS + 1):
        mean = usum[k] / np.maximum(cnt[k], 1)
        out.append(np.where(den[k] > 0, num[k] / np.where(den[k] > 0, den[k], 1), mean))
    if post is not None:
        kp, side0, zn_map, W, R1, R2 = post
        gk_today = S.collapse(out[kp:], 'eng')
        sk = side0[::2 ** kp, ::2 ** kp]
        zk = zn_map[::2 ** kp, ::2 ** kp]
        dist = ndi.distance_transform_edt(sk == 0)  # level-K cells to the nearest far cell (0 on far cells)
        a = np.clip((R2 - dist) / max(R2 - R1, 1e-9), 0, 1) * (sk == 0)
        nb_sum = np.zeros_like(gk_today)
        nb_cnt = np.zeros_like(gk_today)
        for zf_, g in gk_bins:
            m = (np.abs(zk - zf_) <= W).astype(np.float64)
            nb_sum += m * g
            nb_cnt += m
        nb = np.where(nb_cnt > 0, nb_sum / np.maximum(nb_cnt, 1), gk_today)
        a = np.where(nb_cnt > 0, a, 0.0)
        gk = a * nb + (1 - a) * gk_today
        o = S.collapse(out[:kp] + [gk], 'eng')
        return np.clip(o, lo, hi)
    o = S.collapse(out, 'eng', sides, K)
    return np.clip(o, lo, hi)


def read(o, t, pl, name, label, say):
    rows = slice(256, 768)
    if name in ('step', 'nostep', 'ground', 'rim'):
        e = 512
        nlev = float(np.median(t[rows, 100:400])) if name != 'ground' else 1.0
        dn = (-64, -48, -32, -24, -16, -12, -8, -4, -2)
        df = (1, 2, 4, 8, 16, 32, 64)
        lift = [float(np.median(o[rows, e + d] - t[rows, e + d])) / nlev for d in dn]
        far = [float(np.median(o[rows, e + d - 1] - t[rows, e + d - 1])) for d in df]
        band = float((o[rows, e - 16:e - 8] - t[rows, e - 16:e - 8]).mean())
        deep = float((o[rows, e - 75:e - 50] - t[rows, e - 75:e - 50]).mean())
        lp = ndi.gaussian_filter(o - t, 8)[rows, e - 96:e + 96]
        say('%-14s near lift (share of near level) d=%s: %s' % (label, ','.join(str(d) for d in dn),
                                                                ' '.join('%+.3f' % v for v in lift)))
        say('%-14s near band 8..16 px %+.5f, deep 50..75 px %+.5f; far side (abs) d=%s: %s; low-pass(8) |o-t| '
            'max within 96 px %.5f' % ('', band, deep, ','.join(str(d) for d in df),
                                       ' '.join('%+.5f' % v for v in far), float(np.abs(lp).max())))
    elif name == 'hair':
        prof_o = np.median(o[rows, 680:721], 0)
        prof_t = np.median(t[rows, 680:721], 0)
        ridge_o = float(prof_o[[0, 1, 2, -3, -2, -1]].mean() - prof_o[18:23].min())
        ridge_t = float(prof_t[[0, 1, 2, -3, -2, -1]].mean() - prof_t[18:23].min())
        halo = [float(np.median(o[rows, 700 + d] - t[rows, 700 + d])) for d in (4, 8, 16, 32)]
        say('%-14s hair depth below its surround: %.5f (truth %.5f, ratio %.3f); o - t at 4/8/16/32 px: %s' % (
            label, ridge_o, ridge_t, ridge_o / ridge_t, ' '.join('%+.5f' % v for v in halo)))
    elif name == 'slope':
        d = o - t
        lp = ndi.gaussian_filter(d, 8)[rows, 64:-64]
        say('%-14s low-pass(8) o - t: mean %+.5f, max |.| %.5f; at x 480..544 max |.| %.5f' % (
            label, float(lp.mean()), float(np.abs(lp).max()), float(np.abs(ndi.gaussian_filter(d, 8)[rows, 480:544]).max())))
    # flat-region controls: residual noise and texture fidelity in the interiors
    for x0, x1, tag in ((100, 400, 'near/left'), (650, 950, 'far/right')):
        d = (o - t)[rows, x0:x1]
        hp = d - ndi.gaussian_filter(d, 4)
        bo = o[rows, x0:x1] - ndi.gaussian_filter(o[rows, x0:x1], 2)
        bt = t[rows, x0:x1] - ndi.gaussian_filter(t[rows, x0:x1], 2)
        c = float((bo * bt).sum() / np.sqrt((bo ** 2).sum() * (bt ** 2).sum() + 1e-30))
        say('%-14s   interior %s: residual high-pass rms %.6f, texture corr with truth %.4f, mean o-t %+.6f' % (
            '', tag, float(hp.std()), c, float(d.mean())))


def sides_from(pl, shift=0, jitter=0, forced=False):
    if forced:
        return S.side_levels((np.arange(SIZE)[None, :] * np.ones((SIZE, 1)) >= 512).astype(np.int8), N_BANDS)
    s = pl['side'].astype(np.int8)
    if shift:
        s = np.roll(s, shift, axis=1)
        if shift > 0:
            s[:, :shift] = s[:, shift:shift + 1]
        else:
            s[:, shift:] = s[:, shift - 1:shift]
    if jitter:
        r = np.random.default_rng(5).integers(-jitter, jitter + 1, size=SIZE)
        s = np.stack([np.roll(s[i], r[i]) for i in range(SIZE)])
    return S.side_levels(s, N_BANDS)


def main():
    name, outp = sys.argv[1], sys.argv[2]
    arms = sys.argv[3:] or ['today']
    out = open(outp, 'w')

    def say(s):
        print(s, flush=True)
        out.write(s + '\n')

    pl = plant(name)
    t = truth(pl)
    say('plant %s, %d frames, noise %.4f; truth near/left %.4f far/right %.4f' % (
        name, len(DEPTHS), SIGMA_N, float(t[256:768, 100:400].mean()), float(t[256:768, 650:950].mean())))
    ref = None
    for arm in arms:
        t0 = time.time()
        win = 6 if arm.startswith('win') else None
        zmap = None
        if arm.startswith('winbad'):
            # the window's depth map wrong where it is hardest: near-side cells within 16 px of the step read the
            # depth between the two surfaces (30), as the preview map reads the close-up's band
            zmap = pl['zmap'].copy()
            zmap[:, 496:512] = 30.0
        win_near_only = arm.startswith('wn')
        if win_near_only:
            win = 6
        sides = K = None
        fine_only = False
        a = arm.split('+')[-1] if '+' in arm else arm
        if a.endswith('/f'):
            fine_only = True
            a = a[:-2]
        S.ONLY = None
        post = None
        if a.startswith('post'):
            spec = a[4:]
            bad = spec.endswith('/bad')
            spec = spec.replace('/bad', '')
            forced_split = spec.endswith('/forced')
            spec = spec.replace('/forced', '')
            kp = int(spec.split('@')[0])
            shift = int(spec.split('@')[1]) if '@' in spec else 0
            s0 = pl['side'].astype(np.int8)
            if forced_split:
                # failing input for the slope: a near/far label at x = 512 although the depth is continuous
                s0 = (np.arange(SIZE)[None, :] * np.ones((SIZE, 1)) >= 512).astype(np.int8)
            if shift:
                s0 = np.roll(s0, shift, axis=1)
                if shift > 0:
                    s0[:, :shift] = s0[:, shift:shift + 1]
                else:
                    s0[:, shift:] = s0[:, shift - 1:shift]
            znm = pl['zmap'].copy()
            if bad:
                znm[:, 496:512] = 30.0
            r1, r2 = (32, 48) if kp == 2 else (16, 24)
            post = (kp, s0, znm, 6, r1, r2)
            a = ''
        if a.startswith('near'):
            S.ONLY = 0
            a = 'side' + a[4:]
        if a.startswith('side'):
            spec = a[4:]
            K = int(spec.split('@')[0])
            shift, jit = 0, 0
            if '@' in spec:
                q = spec.split('@')[1]
                if q.startswith('j'):
                    jit = int(q[1:])
                else:
                    shift = int(q)
            sides = sides_from(pl, shift, jit)
        elif a == 'forced':
            K = 2
            sides = sides_from(pl, forced=True)
        o = fold(pl, sides, K, win, fine_only, zmap, win_near_only, post)
        S.ONLY = None
        if arm == 'today':
            ref = o
        read(o, t, pl, name, arm, say)
        extra = '' if ref is None or arm == 'today' else ', max |arm - today| %.5f' % float(np.abs(o - ref).max())
        say('%-14s   (%.0f s%s)' % ('', time.time() - t0, extra))
    out.close()


if __name__ == '__main__':
    main()
