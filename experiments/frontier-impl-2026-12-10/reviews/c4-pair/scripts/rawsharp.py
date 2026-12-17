"""Review of lane c4-pair: single RAW frames, f/7.1 against f/8, at best focus, with a noise floor from the same
capture. No render, no fold, no restoration.

    python -I rawsharp.py frames        tile band powers of member 1 of every base group, every arm (cached)
    python -I rawsharp.py noise         temporal noise from member 1 against its diagonal partner (same scene points)
    python -I rawsharp.py lamp          lamp watts and level per base group, every arm (from events.jsonl)
    python -I rawsharp.py report        best-focus amplitude ratios, focus offsets and their course along each run

RAW route (AGENTS.md): each .straw restored by strehl-raw-archive (the rig-day2 worktree's release build; its
`restore` verifies every original byte) into this review's scratch and deleted at once; rawpy, raw_image_visible
copied INSIDE the context, cropped to the active area, black removed per site. Checked against an independent
reading: the lane's levels.py (its own restore and decode) gives per-plane G2/G1 and G3/G1 level ratios; this
script's tile means must agree with them (printed by `report`).

Green: the green sites zero-filled, then the 4-neighbour mean at red and blue sites (a fixed linear filter, the same
for every frame). Bands B1 0.06-0.15, B2 0.15-0.30 lie inside the green quincunx's alias-free diamond for any
content below 0.354 cycles/px on the diagonals; B3 0.30-0.41 does not (read B3 here as indicative only).

Tiles: the lane's detail and glint tiles (chosen on G1's master), and its flat and ground tiles, placed in each frame
by an affine from 256 px phase correlation of the frame's green against G1's master green (an.geom), whole-pixel.
Per tile and frame: Hann-weighted mean m and band powers P_b of the 64 px Hann tile; normalised q_b = P_b / m^2.

Best focus per tile: the plane with the largest q_B2, refined by a parabola in log q_B2 over it and its neighbours
(the peak value and the fractional plane). Noise: N_b(m) from member 1 minus its diagonal partner (the pixel-shift
member that puts green sites on the same scene points) on flat and ground tiles, power / 2, fitted as a + c m per
band and arm. Signal at best focus S_b = P_b,peak - N_b(m). Amplitude ratio per tile sqrt(S_X / S_Y) / (m_X / m_Y).
Fooled: UP for the arm whose peak is sampled closer to its true peak (the step is the same, the depth of field is
not); DOWN by a noise model that is too high for that arm. Failing input: the same frames blurred 0.3 px must read
the Gaussian's transfer (control `blur` in report, made from G1's frames).
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import rawpy  # noqa: E402
import scipy.fft as sfft  # noqa: E402
from scipy.ndimage import convolve  # noqa: E402

import c4an  # noqa: E402
import an  # noqa: E402

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day8')
ARMS = {'G1': 'stack-1797456971587-91147', 'G2': 'stack-1797458847623-91147', 'G3': 'stack-1797460384426-91147'}
ARCHIVE = pathlib.Path('C:/strehl-scratch/impl/wt/rig-day2/target/release/strehl-raw-archive.exe')
SCR = pathlib.Path('C:/strehl-scratch/impl/review-c4-pair')
TMP = SCR / 'tmp-raw'
CACHE = SCR / 'raw'
RES = HERE.parent / 'results'
KER = np.array([[0, .25, 0], [.25, 1, .25], [0, .25, 0]], np.float32)
MASKS = dict(c4an.MASK)
NOISE_PLANES = (4, 10, 16, 22, 28)


def base_groups(arm):
    out = {}
    for line in open(CAPS / ARMS[arm] / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        if d.get('tier', 'base') != 'base':
            continue
        files = sorted(d['response']['files'], key=lambda f: f['member_index'])
        out[d['ordinal'] + 1] = dict(files=[f['name'] for f in files], target=d['target'], at=e['unix_ms'],
                                     lamp=d.get('lamp', {}))
    return out


def decode(arm, name):
    tmp = TMP / (sys.argv[1] + '-' + arm)   # one folder per command and arm: frame names repeat between arms
    tmp.mkdir(parents=True, exist_ok=True)
    src = CAPS / ARMS[arm] / (name + '.straw')
    path = tmp / name
    if path.exists():
        path.unlink()
    r = subprocess.run([str(ARCHIVE), 'restore', str(src), '--output-dir', str(tmp)], capture_output=True, text=True)
    assert r.returncode == 0, (r.returncode, r.stderr)
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            s = raw.sizes
    finally:
        path.unlink()
    t, l, h, w = s.crop_top_margin, s.crop_left_margin, s.crop_height, s.crop_width
    img = img[t:t + h, l:l + w].astype(np.float32)
    gmask = np.zeros((2, 2), bool)
    blk = np.zeros((2, 2), np.float32)
    for y in (0, 1):
        for x in (0, 1):
            gmask[y, x] = desc[pat[y, x]] == 'G'
            blk[y, x] = black[pat[y, x]]
    H, W = img.shape
    gm = np.tile(gmask, (H // 2, W // 2))
    img -= np.tile(blk, (H // 2, W // 2))
    return img, gm


def green_full(img, gm):
    z = np.where(gm, img, 0).astype(np.float32)
    return convolve(z, KER, mode='reflect')


def tilestats(g, ys, xs, blur=None):
    w = an.WIN / an.WIN.sum()
    Hb = None if blur is None else np.exp(-4 * np.pi ** 2 * blur ** 2 * an.FR ** 2)
    H, W = g.shape
    ys = np.clip(ys, 0, H - an.S)
    xs = np.clip(xs, 0, W - an.S)
    m = np.empty(len(ys))
    P = {k: np.empty(len(ys)) for k in MASKS}
    for i0 in range(0, len(ys), 4096):
        t = np.stack([g[y:y + an.S, x:x + an.S] for y, x in zip(ys[i0:i0 + 4096], xs[i0:i0 + 4096])]).astype(
            np.float32)
        m[i0:i0 + len(t)] = (t * w).sum((1, 2))
        t -= t.mean((1, 2), keepdims=True)
        F = sfft.fft2(t * an.WIN, workers=8)
        for k, mk in MASKS.items():
            P[k][i0:i0 + len(t)] = (np.abs(F[:, mk]) ** 2 * (1 if Hb is None else Hb[mk])).sum(1)
    return m, P


_ref = {}


def ref():
    if 'g' not in _ref:
        sel = c4an.load_sel()
        u = c4an.used(sel)
        _ref['g'] = np.asarray(an.green('rigG1'), dtype=np.float32)
        _ref['sel'] = sel
        _ref['u'] = u
        _ref['box'] = c4an.box_of(sel)
    return _ref


def place(g):
    r = ref()
    gm = an.geom(r['g'], g, r['box'])
    sel, u = r['sel'], r['u']
    ys, xs = sel['ys'][u], sel['xs'][u]
    sy, sx = an.shift_at(gm, ys + an.S / 2, xs + an.S / 2)
    return gm, ys + np.rint(sy).astype(int), xs + np.rint(sx).astype(int)


def frames():
    CACHE.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        bg = base_groups(arm)
        for p in sorted(bg):
            out = CACHE / ('%s-p%02d.npz' % (arm, p))
            if out.exists():
                continue
            img, gmk = decode(arm, bg[p]['files'][0])
            g = green_full(img, gmk)
            del img
            gm, ty, tx = place(g)
            m, P = tilestats(g, ty, tx)
            extra = {}
            if arm == 'G1':
                _, Pb = tilestats(g, ty, tx, blur=0.3)   # planted 0.3 px Gaussian on the tile spectra (power x H^2)
                extra = {'Pb_' + k: v for k, v in Pb.items()}
            np.savez(out, m=m, ty=ty, tx=tx, **{'P_' + k: v for k, v in P.items()}, **extra)
            (CACHE / ('%s-p%02d.json' % (arm, p))).write_text(json.dumps(dict(geom=gm, file=bg[p]['files'][0])))
            print(arm, p, bg[p]['files'][0], 'affine rms %.2f used %d/%d' % (gm['rms'], gm['used'], gm['of']),
                  flush=True)
            del g


def partner(arm, p):
    """Which member, shifted by which diagonal (dy, dx), puts its green sites on member 1's scene points: the
    candidate with the smallest residual on the central 2000 x 2000 px."""
    bg = base_groups(arm)
    a, gm = decode(arm, bg[p]['files'][0])
    best = None
    c = (slice(2168, 4168), slice(3752, 5752))
    for k in (1, 2, 3):
        b, _ = decode(arm, bg[p]['files'][k])
        for dy in (-1, 1):
            for dx in (-1, 1):
                bs = np.roll(b, (dy, dx), axis=(0, 1))
                d = (a - bs)[c][gm[c]]
                v = float(np.median(np.abs(d)))
                if best is None or v < best[0]:
                    best = (v, k, dy, dx)
        del b
    return best


def noise():
    CACHE.mkdir(parents=True, exist_ok=True)
    found = {}
    for arm in ARMS:
        found[arm] = partner(arm, 16)
        print(arm, 'partner (median |diff|, member index, dy, dx)', found[arm], flush=True)
    for arm in ARMS:
        bg = base_groups(arm)
        _, k, dy, dx = found[arm]
        for p in NOISE_PLANES:
            out = CACHE / ('%s-noise-p%02d.npz' % (arm, p))
            if out.exists():
                continue
            a, gm = decode(arm, bg[p]['files'][0])
            b, _ = decode(arm, bg[p]['files'][k])
            d = a - np.roll(b, (dy, dx), axis=(0, 1))
            del b
            ga = green_full(a, gm)
            _, ty, tx = place(ga)
            m, _P = tilestats(ga, ty, tx)
            del ga, a
            gd = green_full(d, gm)
            _, P = tilestats(gd, ty, tx)
            np.savez(out, m=m, **{'N_' + kk: v / 2 for kk, v in P.items()})
            print(arm, 'noise plane', p, flush=True)
    (CACHE / 'partners.json').write_text(json.dumps(found))


def lamp():
    out = {}
    for arm in ARMS:
        bg = base_groups(arm)
        out[arm] = [dict(plane=p, watts=bg[p]['lamp'].get('watts'), on_for_s=bg[p]['lamp'].get('on_for_s'),
                         voltage=bg[p]['lamp'].get('voltage')) for p in sorted(bg)]
        w = np.array([r['watts'] for r in out[arm]], float)
        print('%s lamp watts first %.1f last %.1f min %.1f max %.1f; on for %.0f..%.0f s' % (
            arm, w[0], w[-1], w.min(), w.max(), out[arm][0]['on_for_s'], out[arm][-1]['on_for_s']))
    (RES / 'raw-lamp.json').write_text(json.dumps(out, indent=1) + '\n')


def load(arm):
    bg = base_groups(arm)
    planes = sorted(bg)
    z = [np.load(CACHE / ('%s-p%02d.npz' % (arm, p))) for p in planes]
    m = np.stack([a['m'] for a in z])
    P = {k: np.stack([a['P_' + k] for a in z]) for k in MASKS}
    return planes, m, P


def noise_model(arm, flat):
    out = {}
    zs = [np.load(CACHE / ('%s-noise-p%02d.npz' % (arm, p))) for p in NOISE_PLANES]
    m = np.concatenate([z['m'][flat] for z in zs])
    for k in MASKS:
        n = np.concatenate([z['N_' + k][flat] for z in zs])
        ok = (m > 0) & np.isfinite(n)
        A = np.stack([np.ones(ok.sum()), m[ok]], 1)
        coef = np.linalg.lstsq(A, n[ok], rcond=None)[0]
        out[k] = coef
    return out


def peak(q, logq=True):
    """(peak value, fractional plane index) per tile from q (planes x tiles), parabola in log q around the max."""
    i = np.argmax(q, 0)
    n = q.shape[0]
    i = np.clip(i, 1, n - 2)
    cols = np.arange(q.shape[1])
    a, b, c = (np.log(np.maximum(q[i - 1, cols], 1e-30)), np.log(np.maximum(q[i, cols], 1e-30)),
               np.log(np.maximum(q[i + 1, cols], 1e-30)))
    den = a - 2 * b + c
    off = np.where(den < 0, 0.5 * (a - c) / np.where(den == 0, -1, den), 0.0)
    off = np.clip(off, -0.5, 0.5)
    val = np.exp(b - 0.25 * (a - c) * off)
    return val, i + off, i


def report():
    sel = c4an.load_sel()
    u = c4an.used(sel)
    det = (sel['c_detail'] | sel['c_glint'])[u]
    flat = (sel['c_flat_dim'] | sel['c_flat_mid'] | sel['c_flat_bright'] | sel['c_ground'])[u]
    ys, xs = sel['ys'][u], sel['xs'][u]
    blk = (ys // 512) * 100 + xs // 512
    rng = np.random.default_rng(7)

    def boot(v, m):
        v, b = v[m], blk[m]
        ok = np.isfinite(v)
        v, b = v[ok], b[ok]
        ub = np.unique(b)
        idx = {k: np.nonzero(b == k)[0] for k in ub}
        meds = [np.median(v[np.concatenate([idx[k] for k in rng.choice(ub, len(ub))])]) for _ in range(400)]
        return [round(float(np.percentile(meds, 5)), 4), round(float(np.percentile(meds, 95)), 4)]
    D = {}
    for arm in ARMS:
        planes, m, P = load(arm)
        nm = noise_model(arm, flat)
        q2 = P['B2'] / m ** 2
        pk, fp, ip = peak(q2)
        cols = np.arange(q2.shape[1])
        mp = m[ip, cols]
        S = {}
        for k in ('B1', 'B2', 'B3'):
            Pp = P[k][ip, cols] * (pk / q2[ip, cols]) if k == 'B2' else P[k][ip, cols]
            N = nm[k][0] + nm[k][1] * mp
            S[k] = np.maximum(Pp - N, 1e-30)
            S[k + '_noise_frac'] = N / Pp
        D[arm] = dict(m=mp, S=S, fp=fp, ip=ip, planes=planes, mall=m, nm=nm)
    # the depth band and good tiles: peak inside planes 3..29 in all arms (not at the run's ends)
    inside = np.ones(len(ys), bool)
    for arm in ARMS:
        inside &= (D[arm]['ip'] >= 2) & (D[arm]['ip'] <= 28)
    m_use = det & inside
    out = dict(n=int(m_use.sum()), noise_models={a: {k: [float(c) for c in D[a]['nm'][k]] for k in MASKS} for a in ARMS})
    print('tiles: detail+glint %d, peak inside planes 3..29 in every arm %d' % (det.sum(), m_use.sum()))
    for a in ARMS:
        print('%s noise fraction of peak power, median: B2 %.4f B3 %.4f' % (
            a, np.median(D[a]['S']['B2_noise_frac'][m_use]), np.median(D[a]['S']['B3_noise_frac'][m_use])))
        out['noise_frac_' + a] = {k: float(np.median(D[a]['S'][k + '_noise_frac'][m_use])) for k in ('B1', 'B2', 'B3')}
    for name, (X, Y) in (('f71_over_f8', ('G2', 'G1')), ('null', ('G3', 'G1')), ('f71_over_repeat', ('G2', 'G3'))):
        L = D[X]['m'] / D[Y]['m']
        r = dict(L=float(np.median(L[m_use])))
        for k in ('B1', 'B2', 'B3'):
            v = np.sqrt(D[X]['S'][k] / D[Y]['S'][k]) / L
            r[k] = dict(median=round(float(np.median(v[m_use])), 4), ci=boot(v, m_use))
        # focus: fractional peak plane difference in units (step 8)
        df = 8 * (D[X]['fp'] - D[Y]['fp'])
        r['focus_offset_units'] = float(np.median(df[m_use]))
        # by third of the run (by Y's peak plane)
        r['by_third'] = []
        for lo, hi in ((2, 11), (11, 20), (20, 29)):
            mm = m_use & (D[Y]['ip'] >= lo) & (D[Y]['ip'] < hi)
            v = np.sqrt(D[X]['S']['B2'] / D[Y]['S']['B2']) / L
            r['by_third'].append(dict(planes=[lo + 1, hi], n=int(mm.sum()), B2=round(float(np.median(v[mm])), 4),
                                      focus_offset=round(float(np.median(df[mm])), 2)))
        out[name] = r
        print('%-16s L %.4f | B1 %.4f B2 %.4f %s B3 %.4f | focus %+.2f units | thirds B2 %s focus %s' % (
            name, r['L'], r['B1']['median'], r['B2']['median'], r['B2']['ci'], r['B3']['median'],
            r['focus_offset_units'], [t['B2'] for t in r['by_third']], [t['focus_offset'] for t in r['by_third']]))
    # control: G1's own frames with a planted 0.3 px Gaussian, through the same peak, noise and ratio chain
    planes = D['G1']['planes']
    zb = [np.load(CACHE / ('G1-p%02d.npz' % p)) for p in planes]
    Pb = {k: np.stack([a['Pb_' + k] for a in zb]) for k in MASKS}
    mall = D['G1']['mall']
    pkb, fpb, ipb = peak(Pb['B2'] / mall ** 2)
    cols = np.arange(mall.shape[1])
    r = {}
    for k in ('B1', 'B2', 'B3'):
        Pp = Pb[k][ipb, cols] * (pkb / (Pb['B2'][ipb, cols] / mall[ipb, cols] ** 2) if k == 'B2' else 1)
        Sb = np.maximum(Pp - (D['G1']['nm'][k][0] + D['G1']['nm'][k][1] * mall[ipb, cols]), 1e-30)
        v = np.sqrt(Sb / D['G1']['S'][k]) / (mall[ipb, cols] / D['G1']['m'])
        r[k] = round(float(np.median(v[m_use])), 4)
    H = np.exp(-4 * np.pi ** 2 * 0.09 * an.FR ** 2)
    out['control_blur0.3'] = dict(read=r, expected_power_mean_sqrt={k: round(float(np.sqrt(H[MASKS[k]].mean())), 4)
                                                                    for k in ('B1', 'B2', 'B3')})
    print('control G1 frames blurred 0.3 px: read', r, 'expected about', out['control_blur0.3'][
        'expected_power_mean_sqrt'])
    # per plane level ratio against the lane's levels.json (an independent restore and decode)
    lv = json.loads((HERE.parent.parent.parent / 'c4-pair' / 'results' / 'levels.json').read_text())
    lane = {r['plane']: r for r in lv if r['tier'] == 'base'}
    mine = []
    for p in range(1, 32):
        i = p - 1
        good = det & (D['G1']['mall'][i] > 0)
        a2 = float(np.median(D['G2']['mall'][i][good] / D['G1']['mall'][i][good]))
        a3 = float(np.median(D['G3']['mall'][i][good] / D['G1']['mall'][i][good]))
        mine.append((p, a2, lane[p]['G2']['median'], a3, lane[p]['G3']['median']))
    d2 = np.array([(a - b) for _, a, b, _, _ in mine])
    d3 = np.array([(a - b) for _, _, _, a, b in mine])
    print('per-plane level G2/G1, this decode minus the lane\'s: median %+.4f max |.| %.4f; G3/G1: %+.4f, %.4f' % (
        np.median(d2), np.abs(d2).max(), np.median(d3), np.abs(d3).max()))
    out['levels_vs_lane'] = mine
    # per-plane sharpness course: for tiles whose peak is at plane p in G1, the ratio at that plane
    (RES / 'rawsharp.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    {'frames': frames, 'noise': noise, 'lamp': lamp, 'report': report}[sys.argv[1]]()
