"""Survey 2, A28 step 1: the system's transfer measured on near-point objects -- the glints of a
stack's four-shot highlight groups -- at the stack's own focus distance and aperture.

  python a28-glint-mtf.py <capture> <index.json> <hl cache> <glints.npz> <out.json> [--s0max 3]

Glints: tracks from glint-track.py on the highlight cache (member 1 of each group); a size parabola
per track (glint-fit.py's), compact (in-focus size under --s0max px^2, fit rms under 1.5), and the
frame nearest the vertex taken. That frame's highlight group is assembled four-shot in a window
around each glint: the four members' whole-photosite offsets against member 1 are found by
correlation over +-2 px (green-normalised luma of the whole frame, at four strips), then each site
takes red, green (two samples, averaged) and blue from the member whose photosite of that colour
saw it. No interpolation and no resampling: the system is lens times photosite aperture.

Per glint and channel, a 32 px window: background (median of the outer ring) removed; skipped if any
member clips in it, or if under 80 % of the green light within 12 px of the glint lies within 4 px
(neighbouring sparkle, edges and sheen: on the green-and-gold scarab most "glints" are not isolated);
a Gaussian taper of 5 px about the glint (the control is tapered the same way); normalised
to unit sum; power spectrum minus its white floor (the mean power in the frequency corners).
The channel MTF is the square root of the mean over glints, radially and in four direction sectors,
and by field thirds. It is the system's MTF times the glints' own spectrum: a glint has a size, so
this is a lower bound on the system's transfer; the smallest third of the glints shows how much.

Fitted per channel: the diffraction cutoff whose MTF_diff(f/fc) x sinc(fx) sinc(fy), averaged over
the same frequencies, best matches the measured MTF over 0.05-0.45 cycles/photosite (least squares).
Control first: synthetic Airy points at known cutoffs (0.50, 0.65, 0.80), photosite-integrated, at
random sub-photosite phases with photon noise, measured by the same spectral code, must read their
cutoffs back.
"""
import json
import math
import pathlib
import sys

import numpy as np
import rawpy
from scipy import ndimage, special

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'improvement-opportunities-2026-12-05' / 'analysis'))
import raws  # noqa: E402

W = 32
PIN = 16383 - 64


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


# ---------------------------------------------------------------- spectra and the model
FY, FX = np.meshgrid(np.fft.fftfreq(W), np.fft.fftfreq(W), indexing='ij')
FR = np.hypot(FX, FY)
SECTOR = (np.round((np.arctan2(FY, FX) % math.pi) / (math.pi / 4)).astype(int)) % 4
BINW = 1.0 / W
RBIN = np.minimum((FR / BINW + 0.5).astype(int), W)
CENTRES = np.arange(W + 1) * BINW
RING = None


def mtf_diff(s):
    s = np.clip(s, 0, 1)
    return (2 / math.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def model_power(fc):
    """Per-bin mean of [MTF_diff(f/fc) sinc(fx) sinc(fy)]^2 over the window's frequencies."""
    m = (mtf_diff(FR / fc) * np.sinc(FX) * np.sinc(FY)) ** 2
    return m


def radial(p, mask=None):
    out = np.zeros(W + 1)
    cnt = np.zeros(W + 1)
    sel = np.ones_like(p, bool) if mask is None else mask
    np.add.at(out, RBIN[sel], p[sel])
    np.add.at(cnt, RBIN[sel], 1)
    with np.errstate(invalid='ignore'):
        return out / cnt


def fit_fc(power, mask=None):
    """Cutoff (0.30-1.00) whose model power matches the measured power, as MTFs, over 0.05-0.45."""
    meas = np.sqrt(np.maximum(radial(power, mask), 0))
    band = (CENTRES > 0.05) & (CENTRES < 0.45) & np.isfinite(meas)
    best = (math.inf, None)
    for fc in np.arange(0.30, 1.0005, 0.002):
        mod = np.sqrt(radial(model_power(fc), mask))
        r = float(((meas[band] - mod[band]) ** 2).sum())
        if r < best[0]:
            best = (r, fc)
    return round(float(best[1]), 3), meas


CORNER = FR > 0.62
YY, XX = np.mgrid[-W // 2:W // 2, -W // 2:W // 2].astype(float)
TAPER_SIGMA = 5.0
ISOLATION = 0.80          # share of the window's light within 4 px of the glint, at least


def taper(v, cy=0.0, cx=0.0):
    """A Gaussian of TAPER_SIGMA px about the glint: neighbours' light out of the spectrum."""
    return v * np.exp(-((YY - cy) ** 2 + (XX - cx) ** 2) / (2 * TAPER_SIGMA ** 2))


def isolation(v, cy=0.0, cx=0.0):
    """Light within 4 px of the glint over light within 12 px, signed (noise cancels)."""
    r = np.hypot(YY - cy, XX - cx)
    total = float(v[r <= 12].sum())
    return float(v[r <= 4].sum()) / total if total > 0 else 0.0


def window_power(v):
    """v (W,W) background-removed unit-sum window -> power spectrum minus its white floor, the mean
    power past 0.62 cycles/photosite (the frequency corners): the background's and the glint's own
    photon noise. Any cutoff the estimates allow (at most 0.78) passes under 1e-3 of the power there."""
    p = np.abs(np.fft.fft2(v)) ** 2
    return p - float(p[CORNER].mean())


# ---------------------------------------------------------------- four-shot assembly
def letters(pattern, colours):
    pat = np.array(pattern)
    return np.array([[colours[pat[y, x]] for x in (0, 1)] for y in (0, 1)])


def member_offsets(frames, black):
    """Whole-photosite (dy, dx) of each member against member 1: the shift that best overlays
    member k on member 1, green-normalised luma (3x3 binned sum, which mixes the CFA), +-2 px."""
    def luma(a):
        v = a.astype(np.float32) - black
        return ndimage.uniform_filter(v, 2)
    h, w = frames[0].shape
    y0, y1, x0, x1 = h // 2 - 600, h // 2 + 600, w // 2 - 1600, w // 2 + 1600
    ref = luma(frames[0][y0:y1, x0:x1])[4:-4, 4:-4]
    out = [(0, 0)]
    for f in frames[1:]:
        m = luma(f[y0 - 2:y1 + 2, x0 - 2:x1 + 2])
        best = (math.inf, (0, 0))
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                b = m[6 + dy:6 + dy + ref.shape[0], 6 + dx:6 + dx + ref.shape[1]]
                k = float((ref * b).sum() / max((b * b).sum(), 1e-9))
                err = float(((ref - k * b) ** 2).mean())
                if err < best[0]:
                    best = (err, (dy, dx))
        out.append(best[1])
    return out


def assemble(frames, offsets, letter, y0, x0, black):
    """RGB (3, W, W) at member-1 sites y0.., x0..; and whether any sample clips."""
    rgb = np.zeros((3, W, W))
    cnt = np.zeros((3, W, W))
    clip = False
    ys, xs = np.mgrid[y0:y0 + W, x0:x0 + W]
    for f, (dy, dx) in zip(frames, offsets):
        yy, xx = ys + dy, xs + dx
        v = f[yy, xx].astype(np.float64)
        clip |= bool((v >= PIN).any())
        col = letter[yy % 2, xx % 2]
        for c, name in enumerate('RGB'):
            m = col == name
            rgb[c][m] += v[m] - black
            cnt[c][m] += 1
    return rgb / np.maximum(cnt, 1), bool((cnt == 0).any()), clip


# ---------------------------------------------------------------- control
def control(rng, fc=0.60, n=300):
    """Airy points of cutoff fc integrated over the photosite (4 x 4), random sub-photosite phases,
    photon noise on 20,000 counts over a background of 20: the spectral path alone (window,
    background, floor, fit), which the assembly feeds."""
    yy, xx = np.mgrid[-W // 2:W // 2, -W // 2:W // 2].astype(float)
    acc = np.zeros((W, W))
    for _ in range(n):
        py, px = rng.random(2) - 0.5
        # supersample the photosite aperture 4 x 4
        img = np.zeros((W, W))
        for sy in (-0.375, -0.125, 0.125, 0.375):
            for sx in (-0.375, -0.125, 0.125, 0.375):
                # Airy intensity [2 J1(v)/v]^2, v = pi r / (lambda N) = pi fc r for the cutoff fc
                v = math.pi * fc * np.hypot(yy + sy - py, xx + sx - px)
                v = np.where(v == 0, 1e-9, v)
                img += (2 * special.j1(v) / v) ** 2
        img *= 20000 / img.sum()
        img = rng.poisson(img + 20).astype(float)
        ring = np.hypot(yy, xx) > W // 2 - 3
        img -= np.median(img[ring])
        img = taper(img, py, px)
        acc += window_power(img / img.sum())
    return fit_fc(acc / n)[0]


def main():
    cap, index, hl, gpath, out = (pathlib.Path(a) for a in sys.argv[1:6])
    s0max = opt('--s0max', 3.0)
    rng = np.random.default_rng(28)
    ctl = {fc: control(rng, fc) for fc in (0.50, 0.65, 0.80)}
    print('control (true -> read):', ctl, flush=True)
    meta = json.loads((hl / 'meta.json').read_text())
    rows = json.loads(index.read_text())
    d = np.load(gpath)
    offs = d['offsets'].astype(float)
    focus = np.array([f['focus'] for f in meta['frames']], float)
    step = float(np.median(np.diff(focus)))
    z = offs * step
    C, ok = d['C'].astype(float), d['ok']
    size = 0.5 * (C[:, :, 0] + C[:, :, 1])
    m = ok & np.isfinite(size) & (size > 0) & (size < 30)
    Z = np.stack([np.ones_like(z), z, z * z], 1)
    A = np.einsum('no,oi,oj->nij', m.astype(float), Z, Z) + 1e-9 * np.eye(3)
    good = m.sum(1) >= 6
    A[~good] = np.eye(3)
    sol = np.linalg.solve(A, np.einsum('no,oi->ni', np.where(m, size, 0), Z)[..., None])[..., 0]
    with np.errstate(invalid='ignore', divide='ignore'):
        z0 = -sol[:, 1] / (2 * sol[:, 2])
        s0 = sol[:, 0] - sol[:, 1] ** 2 / (4 * sol[:, 2])
    res = np.sqrt(np.nanmean(np.where(m, size - (Z @ sol.T).T, np.nan) ** 2, 1))
    zlo = np.where(m, z[None], np.inf).min(1)
    zhi = np.where(m, z[None], -np.inf).max(1)
    compact = good & (sol[:, 2] > 1e-6) & (z0 > zlo) & (z0 < zhi) & (s0 > 0.2) & (s0 < s0max) & (res < 1.5)
    idx = np.nonzero(compact)[0]
    o_best = np.argmin(np.abs(z[None, :] - z0[idx, None]), 1)
    frame = d['frame'][idx] + offs[o_best].astype(int)
    cen = d['cen'][idx, o_best]
    print('compact tracks', len(idx), flush=True)

    by_frame = {}
    for k, (f, c) in enumerate(zip(frame, cen)):
        if 0 <= f < len(focus) and np.isfinite(c).all():
            by_frame.setdefault(int(f), []).append(k)
    letter = None
    black = None
    records = []
    tmp = hl / 'tmp-members'
    for f, ks in sorted(by_frame.items()):
        fr = meta['frames'][f]
        first = next(r for r in rows if r['name'] == fr['name'])
        members = sorted((r for r in rows if r['group'] == first['group'] and r['tier'] == 'highlight'),
                         key=lambda r: r['member'])
        if len(members) != 4:
            continue
        frames = []
        for r in members:
            arw = raws.restore(cap / (r['name'] + '.straw'), tmp)
            with rawpy.imread(str(arw)) as raw:
                frames.append(raw.raw_image_visible.copy())
                if letter is None:
                    letter = letters(raw.raw_pattern.copy(), raw.color_desc.decode())
                    black = float(raw.black_level_per_channel[0])
            arw.unlink()
        offsets = member_offsets(frames, black)
        h, w = frames[0].shape
        for k in ks:
            cy, cx = cen[k]
            y0, x0 = int(round(cy)) - W // 2, int(round(cx)) - W // 2
            if y0 < 4 or x0 < 4 or y0 + W + 4 > h or x0 + W + 4 > w:
                continue
            rgb, hole, clip = assemble(frames, offsets, letter, y0, x0, black)
            if hole or clip:
                records.append({'k': int(k), 'skip': 'clip' if clip else 'hole'})
                continue
            ring = np.hypot(YY, XX) > W // 2 - 3
            fy, fx = cy - (y0 + W // 2), cx - (x0 + W // 2)
            g = rgb[1] - np.median(rgb[1][ring])
            iso = isolation(g, fy, fx)
            if iso < ISOLATION:
                records.append({'k': int(k), 'skip': 'neighbours', 'isolation': iso})
                continue
            powers = []
            for c in range(3):
                v = taper(rgb[c] - np.median(rgb[c][ring]), fy, fx)
                if v.sum() <= 0:
                    break
                powers.append(window_power(v / v.sum()))
            if len(powers) != 3:
                continue
            records.append({'k': int(k), 'y': float(cy), 'x': float(cx), 's0': float(s0[idx[k]]),
                            'peak': float(rgb.max()), 'p': np.stack(powers)})
        print('frame', f, 'plane', fr['plane'], 'offsets', offsets, 'glints', len(ks), flush=True)
    used = [r for r in records if 'p' in r]
    if not used:
        pathlib.Path(out).write_text(json.dumps({'control_true_to_read': ctl, 'glints': 0,
                                                 'skipped': [r.get('skip') for r in records]}, indent=1))
        print('no isolated, unclipped glint: nothing to measure')
        return
    print('measured', len(used), 'skipped', {s: sum(1 for r in records if r.get('skip') == s) for s in ('clip', 'hole', 'neighbours')})
    result = {'control_true_to_read': ctl, 'glints': len(used)}

    def summary(sel, label):
        if not sel:
            print(label, 'no glints')
            return
        P = np.mean([r['p'] for r in sel], 0)
        entry = {'n': len(sel)}
        for c, name in enumerate('RGB'):
            fc, meas = fit_fc(P[c])
            entry[name] = {'fc': fc, 'mtf_at': {f'{f:.2f}': round(float(meas[int(round(f / BINW))]), 3) for f in (0.1, 0.2, 0.3, 0.4)}}
            entry[name]['sectors'] = [fit_fc(P[c], SECTOR == s)[0] for s in range(4)]
        result[label] = entry
        print(label, json.dumps(entry), flush=True)

    summary(used, 'all')
    s0s = np.array([r['s0'] for r in used])
    summary([r for r in used if r['s0'] <= np.percentile(s0s, 33.3)], 'smallest third')
    summary([r for r in used if r['s0'] >= np.percentile(s0s, 66.7)], 'largest third')
    cy, cx = 6336 / 2, 9504 / 2
    rad = np.array([math.hypot(r['y'] - cy, r['x'] - cx) for r in used]) / math.hypot(cy, cx)
    e = np.percentile(rad, [33.3, 66.7])
    for i, (lo, hi) in enumerate(((0, e[0]), (e[0], e[1]), (e[1], 2))):
        summary([r for r, q in zip(used, rad) if lo <= q < hi], f'field third {i + 1} ({lo:.2f}-{min(hi, 1):.2f})')
    pathlib.Path(out).write_text(json.dumps(result, indent=1))
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)


main()
