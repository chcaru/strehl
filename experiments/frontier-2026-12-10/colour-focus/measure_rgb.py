"""Colour-focus lane: per-tile, per-band power of red, green and blue separately for every base group
of a four-shot stack, with a noise-free estimate from adjacent planes.

  python measure_rgb.py <stack folder> <out folder> [--every N] [--planes lo:hi] [--workers N]
                        [--tiers base] [--max-shift 6]

Per plane ``p<plane>.npz`` (resumable). The capture folder is only read; RAWs are restored into
$AUDIT_SCRATCH/tmp and deleted after decoding (audit capture lane's common.decode).

What is measured (tiles: the audit's 256 px grid on the assembled picture, bands.py's bands and rings;
powers are band sums of |FFT|^2 of (tile - tile mean) x Hann, divided by window energy x samples, i.e.
variance in DN^2 carried by the band; divide by level^2 for the audit's contrast unit):

* ``auto[c]``     each channel's own power, c in R, Ga, Gb, B: signal + noise. Ga is green from the
                  member whose photosite at the site is G1, Gb from the G2 one; R and B have one member
                  per site (nominal assembly with the camera's fixed sequence, no residual correction).
* ``gg``          Re cross-power of Ga and Gb inside the group (the audit's signal estimator; green only).
* ``pair[c]``     Re cross-power of channel c in this plane and in the previous measured plane, after
                  the tile's translation between the two planes (measured on green, the same for every
                  channel) is taken out as a phase ramp. Noise of two planes is independent, so this is
                  signal only, for every colour alike: sqrt(P_k P_k-1) x coherence. Through focus it has
                  the shape of the power curve, centred between the two planes.
* ``shift``       that translation (dy, dx; photosites), ``shift_q`` its normalised correlation peak,
                  ``shift_src`` 1 where the tile's own estimate was used, 0 where the plane pair's
                  robust similarity fit stood in.
* ``lat[c]``      displacement of R and of B against green inside the plane (dy, dx; photosites) with
                  its correlation peak, from the band-passed cross-correlation with G = (Ga + Gb) / 2.
* ``level[c]``, ``clip`` (share of sites clipped in any member), ``peak``.

What fools it: clipped glints (clip > 0 tiles are flagged, the analysis drops them); a tile whose
planes are mis-registered loses pair power in the fine bands (a loss, common to the three colours);
members misplaced inside a group add an incoherent parity pattern to ``auto`` (not to ``pair``).
"""
import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time
import traceback

import numpy as np
import scipy.fft as sfft

AUDIT = pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'capture'
sys.path.insert(0, str(AUDIT))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\frontier\colour-focus')
import bands  # noqa: E402
import common  # noqa: E402
from register import A7CR_SEQUENCE  # noqa: E402

T = bands.T
CH = ('R', 'Ga', 'Gb', 'B')
NB = len(bands.BANDS)
NP = len(bands.PROFILE_EDGES) - 1
FFT_WORKERS = 2


def assemble_rgb(cfas, offsets, pattern):
    """Four members -> full-resolution R, Ga, Gb, B of the same sites (cropped 2 px each side) and the
    member index each came from. Same convention as bands.assemble_greens."""
    H, W = cfas[0].shape
    m = 2
    out = {c: np.zeros((H - 2 * m, W - 2 * m), np.float32) for c in CH}
    seen = {c: np.zeros((2, 2), bool) for c in CH}
    name = {'R': 'R', 'G1': 'Ga', 'G2': 'Gb', 'B': 'B'}
    for cfa, (sy, sx) in zip(cfas, offsets):
        # out row r is site y = m + r; member photosite q = site - s; its parity picks the colour
        sub = cfa[m - sy:H - m - sy, m - sx:W - m - sx]
        for y in (0, 1):
            for x in (0, 1):
                r0, c0 = (y + sy - m) % 2, (x + sx - m) % 2
                c = name[pattern[y][x]]
                out[c][r0::2, c0::2] = sub[r0::2, c0::2]
                seen[c][r0, c0] = True
    for c in CH:
        if not seen[c].all():
            raise ValueError('sequence does not cover every site for ' + c)
    return out


_s = bands._setup(T, 1.0)
HC = T // 2 + 1                                   # half-spectrum columns (rfft2)
_fy = _s['fy'].astype(np.float32)                 # (T, 1)
_fx = _s['fx'][:, :HC].astype(np.float32).copy()  # (1, HC)
_fx[0, -1] = 0.5                                  # rfft's last column is +Nyquist
_fr = np.hypot(_fy, _fx)
_BP = ((_fr >= 0.02) & (_fr < 0.30)).astype(np.float32)        # band-pass for registration
_WG = np.full((T, HC), 2.0, np.float32)           # Hermitian weights: full-plane sum from the half
_WG[:, 0] = 1.0
_WG[:, -1] = 1.0
_BAND = _s['band'][:, :HC]
_PROF = _s['prof'][:, :HC]
_norm = _s['wE'] * T * T
_HANN = _s['hann'].astype(np.float32)


def tile_ffts(img, ny, nx):
    """-> complex64 (ny, nx, T, HC) half spectrum of (tile - mean) x Hann, and the means (ny, nx)."""
    F = np.empty((ny, nx, T, HC), np.complex64)
    M = np.empty((ny, nx), np.float64)
    for j in range(ny):
        a = img[j * T:(j + 1) * T, :nx * T].reshape(T, nx, T).transpose(1, 0, 2).astype(np.float32)
        m = a.mean((1, 2), dtype=np.float64)
        M[j] = m
        F[j] = sfft.rfft2((a - m[:, None, None].astype(np.float32)) * _HANN, workers=FFT_WORKERS)
    return F, M


def _sum_half(lbl, vals, k):
    flat = lbl.ravel()
    ok = flat >= 0
    idx = flat[ok]
    out = np.zeros((vals.shape[0], k))
    w = _WG.ravel()[ok]
    for t in range(vals.shape[0]):
        out[t] = np.bincount(idx, vals[t].ravel()[ok] * w, minlength=k)[:k]
    return out


def band_sums(vals):
    """vals real Hermitian-symmetric on the half spectrum (ny, nx, T, HC) -> (ny, nx, NB), (ny, nx, NP):
    the full-plane band sums / (window energy x samples) = variance in the band, DN^2."""
    ny, nx = vals.shape[:2]
    v = vals.reshape(ny * nx, T, HC)
    b = _sum_half(_BAND, v, NB).reshape(ny, nx, NB) / _norm
    p = _sum_half(_PROF, v, NP).reshape(ny, nx, NP) / _norm
    return b, p


def displacement(Fa, Fb, max_shift):
    """Translation u (dy, dx) with a(p) ~ b(p - u), per tile, from the band-passed cross-correlation
    refined by the phase slope; and the normalised correlation at the peak."""
    ny, nx = Fa.shape[:2]
    u = np.zeros((ny, nx, 2))
    q = np.zeros((ny, nx))
    r = max_shift
    ar = np.arange(-r, r + 1)
    wsum = _WG * _BP
    for j in range(ny):
        X = Fa[j] * np.conj(Fb[j]) * _BP                       # (nx, T, HC)
        cc = sfft.irfft2(X, s=(T, T), workers=FFT_WORKERS)
        ea = (np.abs(Fa[j]) ** 2 * wsum).sum((1, 2), dtype=np.float64)
        eb = (np.abs(Fb[j]) ** 2 * wsum).sum((1, 2), dtype=np.float64)
        den = np.sqrt(np.maximum(ea * eb, 1e-30)) / (T * T)
        win = cc[:, ar % T][:, :, ar % T]                      # (nx, 2r+1, 2r+1)
        flat = win.reshape(nx, -1)
        k = flat.argmax(1)
        q[j] = flat[np.arange(nx), k] / den
        dy = (k // (2 * r + 1) - r).astype(np.float32)
        dx = (k % (2 * r + 1) - r).astype(np.float32)
        x = X * np.exp(2j * np.pi * (_fy[None] * dy[:, None, None] + _fx[None] * dx[:, None, None])).astype(np.complex64)
        w = np.abs(x) * _WG
        ph = np.angle(x)
        a11 = (w * _fy * _fy).sum((1, 2), dtype=np.float64)
        a12 = (w * _fy * _fx).sum((1, 2), dtype=np.float64)
        a22 = (w * _fx * _fx).sum((1, 2), dtype=np.float64)
        b1 = (w * _fy * ph).sum((1, 2), dtype=np.float64)
        b2 = (w * _fx * ph).sum((1, 2), dtype=np.float64)
        det = a11 * a22 - a12 * a12
        good = (det > 0) & np.isfinite(det)
        det = np.where(good, det, 1.0)
        sy = (a22 * b1 - a12 * b2) / det / (-2 * np.pi)
        sx = (a11 * b2 - a12 * b1) / det / (-2 * np.pi)
        fine = good & (np.abs(sy) < 1) & (np.abs(sx) < 1)
        u[j, :, 0] = dy + np.where(fine, sy, 0.0)
        u[j, :, 1] = dx + np.where(fine, sx, 0.0)
    return u, q


def robust_similarity(u, q, qmin=0.35):
    """Fit u = t + s (p - c) (translation + scale; rotation is far below a tile here) on reliable tiles.
    -> model field (ny, nx, 2) or None."""
    ny, nx = q.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    cy, cx = (ny - 1) / 2.0, (nx - 1) / 2.0
    ok = q > qmin
    if ok.sum() < 12:
        return None
    for _ in range(3):
        A = np.zeros((2 * ok.sum(), 3))
        b = np.zeros(2 * ok.sum())
        n = ok.sum()
        A[:n, 0] = 1
        A[:n, 2] = (yy[ok] - cy)
        b[:n] = u[ok][:, 0]
        A[n:, 1] = 1
        A[n:, 2] = (xx[ok] - cx)
        b[n:] = u[ok][:, 1]
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        model = np.stack([sol[0] + sol[2] * (yy - cy), sol[1] + sol[2] * (xx - cx)], -1)
        res = np.hypot(*(u - model).transpose(2, 0, 1))
        med = np.median(res[ok])
        ok = (q > qmin) & (res < max(3 * med, 0.3))
        if ok.sum() < 12:
            return None
    return model


def measure_plane(stack, g):
    tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
    cfas, clips = [], []
    for name in g['files']:
        c, k, pattern, meta = common.decode(stack, name, tmp)
        cfas.append(c)
        clips.append(k)
    planes = assemble_rgb(cfas, A7CR_SEQUENCE, pattern)
    H, W = planes['R'].shape
    ny, nx = H // T, W // T
    cl = np.zeros((H, W), bool)
    for k in clips:
        cl |= k[2:-2, 2:-2]
    clip = cl[:ny * T, :nx * T].reshape(ny, T, nx, T).mean((1, 3))
    peak = np.zeros((ny, nx))
    F, M = {}, {}
    for c in CH:
        F[c], M[c] = tile_ffts(planes[c], ny, nx)
        peak = np.maximum(peak, planes[c][:ny * T, :nx * T].reshape(ny, T, nx, T).max((1, 3)))
    del planes, cfas, clips
    return F, M, clip, peak


def work(args):
    stack, out, chunk, max_shift = args
    out = pathlib.Path(out)
    done = []
    prev = None
    for idx, g in enumerate(chunk):
        path = out / ('p%04d.npz' % g['plane'])
        # the first plane of a chunk is only the previous plane of the second (its own file is written
        # by the chunk before, except for the very first plane of the stack)
        need_self = not path.exists() and (idx > 0 or g.get('first'))
        need_prev_for_next = idx + 1 < len(chunk) and not (out / ('p%04d.npz' % chunk[idx + 1]['plane'])).exists()
        if not need_self and not need_prev_for_next:
            prev = None
            continue
        t0 = time.time()
        try:
            F, M, clip, peak = measure_plane(stack, g)
            FG = 0.5 * (F['Ga'] + F['Gb'])
            if need_self:
                save = {'clip': clip.astype(np.float32), 'peak': peak.astype(np.float32),
                        'target': np.array(g['target']), 'plane': np.array(g['plane'])}
                for c in CH:
                    save['level_' + c] = M[c].astype(np.float32)
                    b, p = band_sums(np.abs(F[c]) ** 2)
                    save['auto_' + c] = b.astype(np.float32)
                    save['aprof_' + c] = p.astype(np.float32)
                b, p = band_sums((F['Ga'] * np.conj(F['Gb'])).real)
                save['gg'] = b.astype(np.float32)
                save['ggprof'] = p.astype(np.float32)
                for c in ('R', 'B'):
                    u, q = displacement(F[c], FG, 3)
                    save['lat_' + c] = u.astype(np.float32)
                    save['latq_' + c] = q.astype(np.float32)
                if prev is not None:
                    pF, pFG, pM, pplane, ptarget = prev
                    u, q = displacement(FG, pFG, max_shift)
                    model = robust_similarity(u, q)
                    src = (q > 0.35)
                    if model is not None:
                        src &= np.hypot(*(u - model).transpose(2, 0, 1)) < 1.5
                        use = np.where(src[..., None], u, model)
                    else:
                        use = u
                    ramp = np.exp(2j * np.pi * (_fy[None, None] * use[..., 0][..., None, None].astype(np.float32)
                                                + _fx[None, None] * use[..., 1][..., None, None].astype(np.float32))).astype(np.complex64)
                    for c in CH:
                        b, p = band_sums((F[c] * np.conj(pF[c]) * ramp).real)
                        save['pair_' + c] = b.astype(np.float32)
                        save['pprof_' + c] = p.astype(np.float32)
                    b, p = band_sums((FG * np.conj(pFG) * ramp).real)
                    save['pair_G'] = b.astype(np.float32)
                    save['pprof_G'] = p.astype(np.float32)
                    # red and blue against green across the pair (both orders): with these the pair power of
                    # the own band, c - s G for any green-band share s, is pair_c - s pairx_c + s^2 pair_G
                    for c in ('R', 'B'):
                        x = ((F[c] * np.conj(pFG) + FG * np.conj(pF[c])) * ramp).real
                        b, _ = band_sums(x)
                        save['pairx_' + c] = b.astype(np.float32)
                        del x
                    save.update(shift=use.astype(np.float32), shift_raw=u.astype(np.float32), shift_q=q.astype(np.float32),
                                shift_src=src.astype(np.int8), prev_plane=np.array(pplane), prev_target=np.array(ptarget))
                    for c in CH:
                        save['prev_level_' + c] = pM[c].astype(np.float32)
                np.savez_compressed(str(path) + '.part.npz', **save)
                os.replace(str(path) + '.part.npz', path)
            prev = (F, FG, M, g['plane'], g['target'])
            done.append((g['plane'], 'ok', time.time() - t0))
        except Exception:
            done.append((g['plane'], 'error ' + traceback.format_exc(), time.time() - t0))
            prev = None
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('out')
    ap.add_argument('--tiers', default='base')
    ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--planes', default='')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--max-shift', type=int, default=6)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    G = common.groups(a.stack)
    json.dump(G, open(out / 'groups.json', 'w'), indent=0)
    tiers = set(a.tiers.split(','))
    lo, hi = (int(v) for v in a.planes.split(':')) if a.planes else (-10 ** 9, 10 ** 9)
    by_plane = {}
    for g in G:        # the last group taken for a plane supersedes (retakes)
        if g['tier'] in tiers and g['members'] == 4 and g['plane'] is not None and lo <= g['plane'] <= hi:
            by_plane[g['plane']] = g
    planes = sorted(by_plane)[::a.every]
    seq = [dict(by_plane[p]) for p in planes]
    if seq:
        seq[0]['first'] = True
    n = max(1, a.workers)
    size = int(np.ceil(len(seq) / n))
    chunks = []
    for k in range(n):
        lo_i = k * size
        if lo_i >= len(seq):
            break
        chunks.append(seq[max(lo_i - 1, 0):lo_i + size])
    print('groups', len(G), 'planes', len(seq), 'chunks', [len(c) for c in chunks], flush=True)
    t0 = time.time()
    with mp.Pool(len(chunks)) as pool:
        for res in pool.imap_unordered(work, [(a.stack, str(out), c, a.max_shift) for c in chunks]):
            for plane, st, dt in res:
                if st != 'ok':
                    print('plane', plane, st[:3000], flush=True)
            print('chunk done: %d planes, elapsed %.0f s' % (len(res), time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
