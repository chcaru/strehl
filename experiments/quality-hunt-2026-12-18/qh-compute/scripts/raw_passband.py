"""Lane qh-compute, lead 1: the system's passband per colour from the RAWs alone (no engine, no gather, no
fold, no model).

    python -I raw_passband.py <capture> <plane,plane,...> <out.json>

At each named plane the capture holds a base four-shot group (2 s) and a highlight group (0.2 s) at the same
focus position. Each group is assembled in Python to full colour per photosite (members placed at the
integer offsets that minimise the assembly's zipper energy, searched over all assignments and both signs),
black subtracted. Per 256 px tile, the highlight group's colour is registered onto the base group's
(sub-pixel, Fourier shift) and scaled to its level; the real cross-spectrum of the two is signal only (their
noises are independent), ring by ring. Tiles: the in-focus third by the base green's 0.10-0.25 cycles/px
power over its power past 0.55 (where nothing optical remains at any colour here), clipped tiles out.
Reading: per colour, the pooled cross-spectrum S(f) over S at 0.10 cycles/px, with its error from the
spread over tiles; the last ring where S stands 3 errors above zero, and the ring where S falls to 1 % and
to 0.1 % of S(0.10). Restored ARWs go to the lane's scratch and are deleted at the end.
Null built in: past 0.55 cycles/px no colour can hold optical signal at this lens state (blue's DERIVED
cutoff is at most 0.52), so S there must sit within its error of zero; a misregistration or a pattern
common to both groups (fixed-pattern, the assembly) would show there.
"""
import itertools
import json
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.')
import qhc  # noqa: E402

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-raw\experiments\quality-hunt-2026-12-18\qh-raw')
TMP = r'C:\strehl-scratch\impl\qh-compute\tmp'
T = 256
rings = np.arange(0.0, 0.72, 0.02)
cen = qhc.ring_centres(rings)
_fy = np.fft.fftfreq(T)[:, None] * np.ones((1, T))
_fx = np.fft.fftfreq(T)[None, :] * np.ones((T, 1))
# axis lines (edges, row/column patterns) and Nyquist lines (member gain mismatch, the assembly's own
# pattern) are left out of every ring
MASK = (np.abs(_fx) > 1.5 / T) & (np.abs(_fy) > 1.5 / T) & (np.abs(_fx) < 0.5 - 1.5 / T) & \
    (np.abs(_fy) < 0.5 - 1.5 / T)
FR = np.hypot(_fx, _fy)


def masked_cross(a, b):
    w = qhc.hann2(T)
    fa = np.fft.fft2((a - a.mean()) * w)
    fb = np.fft.fft2((b - b.mean()) * w)
    p = np.real(fa * np.conj(fb)) / (w ** 2).sum()
    idx = np.digitize(FR, rings) - 1
    return np.array([p[(idx == i) & MASK].mean() if ((idx == i) & MASK).any() else np.nan
                     for i in range(len(rings) - 1)])


def assemble(members, offs, sign, cfa):
    """members: list of 4 (H, W) float arrays (black subtracted); offs: list of (oy, ox) in {0,1};
    cfa: 2x2 array of colour index 0 R, 1 G, 2 B. Returns (H-2, W-2, 3) with green the mean of its two."""
    h, w = members[0].shape
    M = 3  # margin: offsets may include up to 2 photosites of drift inside a group
    out = np.zeros((h - 2 * M, w - 2 * M, 3))
    cnt = np.zeros((h - 2 * M, w - 2 * M, 3))
    py, px = np.mgrid[M:h - M, M:w - M]
    for m, (oy, ox) in zip(members, offs):
        qy, qx = py + sign * oy, px + sign * ox
        col = cfa[qy % 2, qx % 2]
        v = m[qy, qx]
        for c in range(3):
            k = col == c
            out[:, :, c][k] += v[k]
            cnt[:, :, c][k] += 1
    return out / np.maximum(cnt, 1)


def zipper(img):
    g = img[:, :, 1]
    F = np.abs(np.fft.fft2(g - g.mean())) ** 2
    h, w = g.shape
    return F[h // 2, 0] + F[0, w // 2] + F[h // 2, w // 2]


def member_offsets(members, probe, size=1024, cfa=None):
    """Each member's offset against member 1 (photosites): green interpolated on the colour filter's own
    green sites (fixed to the sensor), low-passed below 0.2 cycles/px so that the sampling pattern locked to
    the sensor (common to every member) cannot vote, then the plain cross-correlation searched at 0.1 px.
    (A phase-only correlation found 0 here: the sensor-locked pattern wins it.)"""
    from scipy.ndimage import convolve, gaussian_filter
    y0, x0 = probe
    gm = np.zeros((size, size))
    for yy in (0, 1):
        for xx in (0, 1):
            if cfa[yy, xx] == 1:
                gm[yy::2, xx::2] = 1
    k = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]]) / 4.0
    def g(m):
        c = m[y0:y0 + size, x0:x0 + size].astype(np.float64)
        return gaussian_filter(convolve(c * gm, k, mode='mirror'), 2.0)
    g0 = g(members[0])
    w = qhc.hann2(size - 128)
    F0 = np.fft.fft2((g0[64:-64, 64:-64] - g0.mean()) * w)
    fy = np.fft.fftfreq(size - 128)[:, None]
    fx = np.fft.fftfreq(size - 128)[None, :]
    offs, raw = [], []
    for m in members:
        gi = g(m)
        Fi = np.fft.fft2((gi[64:-64, 64:-64] - gi.mean()) * w)
        r = F0 * np.conj(Fi)
        c = np.real(np.fft.ifft2(r))
        n_ = c.shape[0]
        iy, ix = np.unravel_index(np.argmax(c), c.shape)
        iy = iy if iy <= n_ // 2 else iy - n_
        ix = ix if ix <= n_ // 2 else ix - n_
        best = (-1e300, 0, 0)
        for dy in iy + np.arange(-0.6, 0.6001, 0.1):
            for dx in ix + np.arange(-0.6, 0.6001, 0.1):
                v = np.real((r * np.exp(2j * np.pi * (fy * dy + fx * dx))).sum())
                if v > best[0]:
                    best = (v, dy, dx)
        raw.append((float(best[1]), float(best[2])))
        offs.append((int(round(best[1])), int(round(best[2]))))
    return offs, raw


def best_assembly(members, cfa, probe):
    """Offsets from registration; the sign (which way a site maps to a photosite) by the zipper energy."""
    offs, raw = member_offsets(members, (probe[0] - 383, probe[1] - 383), cfa=cfa)
    mn = (min(o[0] for o in offs), min(o[1] for o in offs))
    offs = [(o[0] - mn[0], o[1] - mn[1]) for o in offs]
    print('  offsets', offs, 'raw', [('%.2f' % a, '%.2f' % b) for a, b in raw], flush=True)
    assert len({(o[0] % 2, o[1] % 2) for o in offs}) == 4, 'members do not cover the four parities'
    y0, x0 = probe
    crop = [m[y0:y0 + 258, x0:x0 + 258] for m in members]
    best = None
    for sign in (1, -1):
        z = zipper(assemble(crop, offs, sign, cfa))
        if best is None or z < best[0]:
            best = (z, tuple(offs), sign, raw)
    return best


def load_group(files, capture):
    import rawio
    arrs = []
    info0 = None
    for name in files:
        p = rawio.restore(os.path.join(capture, name + '.straw'), TMP)
        a, info = rawio.read_tiff(p)
        a, _ = rawio.active(a, info)
        blk = np.array(info['black'][:4], float) if info['black'] else np.zeros(4)
        a = a.astype(np.float32) - np.float32(blk.mean())
        arrs.append(a)
        info0 = info0 or info
        os.remove(p)
    return arrs, info0


def main():
    capture, planes, out_p = sys.argv[1], [int(v) for v in sys.argv[2].split(',')], sys.argv[3]
    import rawio
    idx = rawio.frame_index(capture)
    os.makedirs(TMP, exist_ok=True)
    acc = {c: [] for c in 'RGB'}
    log = []
    for P in planes:
        grp = {}
        for n, d in idx.items():
            if d['plane'] == P:
                grp.setdefault(d['tier'], []).append((d['member'], n, d['shutter_s']))
        base = [n for _, n, _ in sorted(grp['base'])]
        hil = [n for _, n, _ in sorted(grp['highlight'])]
        mb, info = load_group(base, capture)
        mh, _ = load_group(hil, capture)
        cfa_l = info['cfa']
        cfa = np.array([{0: 0, 1: 1, 2: 2}[int(c)] for c in cfa_l[:4]]).reshape(2, 2)
        H, W = mb[0].shape
        probe = (H // 2 - 129, W // 2 - 129)
        zb, perm, sign, rawb = best_assembly(mb, cfa, probe)
        zh, permh, signh, rawh = best_assembly(mh, cfa, probe)
        log.append({'plane': P, 'cfa': cfa.tolist(), 'base': [perm, sign, float(zb), rawb],
                    'hl': [permh, signh, float(zh), rawh]})
        print('  measured member offsets base', [('%.2f' % a, '%.2f' % b) for a, b in rawb],
              'hl', [('%.2f' % a, '%.2f' % b) for a, b in rawh], flush=True)
        print('plane', P, 'cfa', cfa.tolist(), 'base offsets', perm, sign, 'hl offsets', permh, signh, flush=True)
        white = max(info['white']) if info['white'] else 16383
        # tile loop on assembled crops (assemble per tile to keep memory small)
        cand = []
        for y in range(256, H - 512, T):
            for x in range(256, W - 512, T):
                cb = [m[y - 4:y + T + 4, x - 4:x + T + 4] for m in mb]
                if max(float(c.max()) for c in cb) > 0.95 * (white - 512):
                    continue
                g = assemble(cb, perm, sign, cfa)[1:1 + T, 1:1 + T, 1]
                P2 = np.abs(np.fft.fft2((g / max(g.mean(), 1e-9) - 1) * qhc.hann2(g.shape[0]))) ** 2
                f = qhc.freq_grid(*g.shape)
                s = P2[(f >= 0.20) & (f < 0.30) & MASK].mean()
                cand.append((s, y, x))
        cand.sort(reverse=True)
        keep = cand[:40]
        print('  tiles', len(cand), 'kept', len(keep), 'contrast power 0.20-0.30 %.2e..%.2e' % (keep[-1][0], keep[0][0]),
              flush=True)
        for s, y, x in keep:
            cb = assemble([m[y - 4:y + T + 4 + 24, x - 4:x + T + 4 + 24] for m in mb], perm, sign, cfa)
            ch = assemble([m[y - 4:y + T + 4 + 24, x - 4:x + T + 4 + 24] for m in mh], permh, signh, cfa)
            dy, dx = qhc.phase_corr(cb[:, :, 1], ch[:, :, 1], up=10)
            for c, name in enumerate('RGB'):
                a = cb[:, :, c]
                b = qhc.fourier_shift(ch[:, :, c], dy, dx)
                b = b * (a.mean() / max(b.mean(), 1e-9))
                a, b = a[12:12 + T, 12:12 + T], b[12:12 + T, 12:12 + T]
                acc[name].append(masked_cross(a / a.mean(), b / b.mean()))
        del mb, mh
    res = {'planes': planes, 'assembly': log, 'centres': cen.tolist()}
    for name in 'RGB':
        S = np.array(acc[name])
        m = np.nanmean(S, axis=0)
        e = np.nanstd(S, axis=0) / np.sqrt(len(S))
        ref = np.interp(0.10, cen, m)
        last3 = float(max([c for c, v, er in zip(cen, m, e) if v > 3 * er] or [0]))
        def fall(fr):
            above = [c for c, v in zip(cen, m) if c > 0.1 and v < fr * ref]
            return float(min(above)) if above else None
        res[name] = {'S_rel': (m / ref).tolist(), 'err_rel': (e / ref).tolist(), 'n_tiles': len(S),
                     'last_ring_3sigma': last3, 'falls_to_1pc': fall(0.01), 'falls_to_0.1pc': fall(0.001)}
        print(name, 'tiles', len(S), 'last ring with S > 3 err: %.2f' % last3, '1 %%: %s 0.1 %%: %s' % (
            fall(0.01), fall(0.001)))
        print('   S/S(0.10) by ring:', ' '.join('%.2f:%.4f' % (c, v / ref) for c, v in zip(cen, m) if c >= 0.25))
    json.dump(res, open(out_p, 'w'), indent=1)
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == '__main__':
    main()
