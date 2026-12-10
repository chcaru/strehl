"""Fusion lane, section 3.9: what member placement costs in the ENGINE's assembled plane, by shutter time.

A series is several four-shot groups at one focus position. Each group is rendered as its own plane through
the engine (STREHL_FRAME_PARITY=k-k, restoration off, the lane's render.py: desktop settings, private cache
and map, render.lock held). Planes of one series are then differenced pair by pair.

  python member.py full   <series> <capture>                  group 0, the whole linear master kept as .npy
  python member.py tiles  <series>                            in-focus and flat tiles -> results/member-tiles.json
  python member.py render <series> <capture> <arm> [KEY=VALUE ...] [--twice0] [--groups=N]
                                                              every group as a plane, crops at the tiles
  python member.py score  <series> <arm> [--iso=N] [--groups=N --first=K --maxsep=N --label=S]
                                                              pair differences -> results/member-<series>-<arm><label>.json
  python member.py planes <series> <arm> [--iso=N ...]        per plane: how built, sensor noise, transfer, cost
  python member.py plant  <series> <arm>                      the controls on rendered crops

Units. P = |FFT((a - b) hann)|^2 / sum(hann^2): white noise of variance v in each plane reads 2 v in every bin.
The sensor's part is calibrated on the flat tiles of the same render: v(L) = alpha L + beta fitted on their
0.15-0.45 cy/px power against their level L, and a shape map (the pipeline's noise transfer over the frequency
plane) from the same tiles. A textured tile's reading is its power over alpha L + beta times that shape, so 1
means "what a flat tile of this level reads". Fooled by: flat tiles that are not flat (checked: split halves),
colour (the master's green is a BT.709 mix of the camera's channels; flat and textured tiles are the same
subject), a level range the flat tiles do not cover.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

import numpy as np

import fz

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/frontier/fusion')
RES = HERE / 'results'
LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
CROP, T, M = fz.CROP, fz.T, fz.M
GROUPS = 6
BANDS = [(0.05, 0.15), (0.15, 0.20), (0.20, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.45)]
FYA = np.abs(np.fft.fftfreq(T))[:, None] * np.ones((1, T))
FXA = np.abs(np.fft.fftfreq(T))[None, :] * np.ones((T, 1))
FR = np.hypot(FYA, FXA)
HANN = fz.S['hann']
HSUM = float((HANN ** 2).sum())
REGIONS = {
    'diagonal half-sampling point (fx, fy > 0.42)': (FXA > 0.42) & (FYA > 0.42),
    'half-sampling in x (fx > 0.44, fy < 0.06)': (FXA > 0.44) & (FYA < 0.06),
    'half-sampling in y (fy > 0.44, fx < 0.06)': (FYA > 0.44) & (FXA < 0.06),
}


def take_lock(note):
    while True:
        while QUIET.exists() or RENDER_LOCK.exists():
            time.sleep(0.05)
        try:
            fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            continue
        os.write(fd, ('frontier-fusion %s %s\n' % (note, time.strftime('%Y-%m-%d %H:%M:%S'))).encode())
        os.close(fd)
        if QUIET.exists():
            RENDER_LOCK.unlink(missing_ok=True)
            continue
        return


def render_one(tag, capture, envs):
    """Caller holds render.lock. -> (exit code, render directory, seconds)."""
    t0 = time.time()
    os.environ['FUSION_LOCK_HELD'] = '1'
    try:
        p = subprocess.run([sys.executable, str(HERE / 'render.py'), tag, capture, '--master', *envs], capture_output=True, text=True)
    finally:
        os.environ.pop('FUSION_LOCK_HELD', None)
    return p.returncode, SCR / 'out' / tag, time.time() - t0


def keep_log(rdir, name):
    (RES / 'member-logs').mkdir(parents=True, exist_ok=True)
    src = rdir / 'log.txt'
    if not src.exists():
        return []
    lines = [l.rstrip() for l in open(src, encoding='utf-8', errors='replace')]
    keep = [l for l in lines if re.search(r'pixel shift|pixel-shift|folded|wall |error|Error|refus|measured positions|witness|parit', l)]
    open(RES / 'member-logs' / (name + '.txt'), 'w', encoding='utf-8').write('\n'.join(keep) + '\n')
    return keep


def power(d):
    w = d[M:M + T, M:M + T]
    return np.abs(np.fft.fft2((w - w.mean()) * HANN)) ** 2 / HSUM


def band_mean(P):
    return np.array([P[(FR >= lo) & (FR < hi)].mean() for lo, hi in BANDS])


def cmd_full(series, capture):
    import tifffile
    (SCR / 'member').mkdir(parents=True, exist_ok=True)
    tag = 'mem-%s-full' % series
    take_lock(tag)
    try:
        rc, rdir, dt = render_one(tag, capture, ['STREHL_FRAME_PARITY=0-0', 'STREHL_OPTICAL_RESTORE=off'])
    finally:
        RENDER_LOCK.unlink(missing_ok=True)
    keep = keep_log(rdir, '%s-full' % series)
    print('exit', rc, '%.0f s' % dt)
    print('\n'.join(keep[:60]))
    m = rdir / 'master.tiff'
    a = tifffile.memmap(str(m))
    print('master', a.shape, a.dtype, 'green mean %.5f max %.5f' % (float(a[::8, ::8, 1].mean()), float(a[::8, ::8, 1].max())))
    np.save(SCR / 'member' / ('%s-full.npy' % series), np.asarray(a[:, :, :3], np.float32))
    del a
    for f in ('master.tiff', 'result.tiff'):
        (rdir / f).unlink(missing_ok=True)


def cmd_tiles(series):
    """Grid of 384 px crops every 128 px over the kept master. fine = power in 0.15-0.35 cy/px over the power in
    0.44-0.50 (the pipeline's noise alone reads 1.7-2.0 at every level). Textured: fine > 100, no sample above
    0.7 of white, level above 0.04, at least 200 px apart. Flat: fine < 2.4, no glint (peak < 2.5 x level), at
    least 384 px apart, eight per level bin over the textured tiles' range. For a DIFFERENCE of two planes a tile
    is flat when its gradients are weak; these have less signal than noise in the band."""
    a = np.load(SCR / 'member' / ('%s-full.npy' % series), mmap_mode='r')
    H, W = a.shape[:2]
    rows = []
    for y0 in range(128, H - 128 - CROP, 128):
        for x0 in range(128, W - 128 - CROP, 128):
            g = np.asarray(a[y0:y0 + CROP, x0:x0 + CROP, 1], float)
            w = g[M:M + T, M:M + T]
            P = power(g)
            rows.append(dict(y0=y0, x0=x0, level=float(w.mean()), peak=float(w.max()),
                             fine=float(P[(FR >= 0.15) & (FR < 0.35)].mean() / P[(FR >= 0.44) & (FR < 0.50)].mean())))

    def spaced(cands, dist, n):
        out = []
        for r in cands:
            if all(max(abs(r['y0'] - q['y0']), abs(r['x0'] - q['x0'])) >= dist for q in out):
                out.append(r)
            if len(out) == n:
                break
        return out

    tex = spaced(sorted([r for r in rows if r['fine'] > 100 and r['peak'] < 0.7 and r['level'] > 0.04], key=lambda r: -r['fine']), 200, 30)
    flat = []
    edges = [0.04, 0.08, 0.12, 0.17, 0.23, 0.30]
    for lo, hi in zip(edges[:-1], edges[1:]):
        c = sorted([r for r in rows if r['fine'] < 2.4 and r['peak'] < 2.5 * r['level'] and lo <= r['level'] < hi], key=lambda r: r['fine'])
        flat += spaced(c, 384, 8)
    out = dict(series=series, crop=CROP, tiles=[[r['y0'], r['x0']] for r in tex + flat], kind=['textured'] * len(tex) + ['flat'] * len(flat),
               level=[r['level'] for r in tex + flat], fine=[r['fine'] for r in tex + flat], peak=[r['peak'] for r in tex + flat])
    json.dump(out, open(RES / 'member-tiles.json', 'w'), indent=1)
    print('frame %d x %d; %d grid tiles' % (W, H, len(rows)))
    print('textured: %d tiles, fine %.0f .. %.0f, level %.3f .. %.3f, peak over level median %.1f' % (
        len(tex), tex[-1]['fine'], tex[0]['fine'], min(r['level'] for r in tex), max(r['level'] for r in tex), float(np.median([r['peak'] / r['level'] for r in tex]))))
    print('flat    : %d tiles, fine %.2f .. %.2f, level %.3f .. %.3f' % (len(flat), min(r['fine'] for r in flat), max(r['fine'] for r in flat),
                                                                      min(r['level'] for r in flat), max(r['level'] for r in flat)))


def cmd_render(series, capture, arm, envs, twice0, groups=GROUPS, first=0):
    import tifffile
    tiles = json.load(open(RES / 'member-tiles.json'))['tiles']
    (SCR / 'member').mkdir(parents=True, exist_ok=True)
    todo = [(k, '') for k in range(first, first + groups)] + ([(0, 'b')] if twice0 else [])
    todo = [(k, s) for k, s in todo if not (SCR / 'member' / ('%s-%s-p%d%s.npy' % (series, arm, k, s))).exists()]
    for c0 in range(0, len(todo), 3):
        chunk = todo[c0:c0 + 3]
        take_lock('%s %s planes %s' % (series, arm, ','.join(str(k) for k, _ in chunk)))
        try:
            for k, suf in chunk:
                name = '%s-%s-p%d%s' % (series, arm, k, suf)
                rc, rdir, dt = render_one('mem-' + name, capture, ['STREHL_FRAME_PARITY=%d-%d' % (k, k), 'STREHL_OPTICAL_RESTORE=off', *envs])
                keep_log(rdir, name)
                m = rdir / 'master.tiff'
                if rc != 0 or not m.exists():
                    print(name, 'FAILED exit', rc, flush=True)
                    continue
                a = tifffile.memmap(str(m))
                st = np.zeros((len(tiles), CROP, CROP, 3), np.float32)
                for n, (y0, x0) in enumerate(tiles):
                    st[n] = a[y0:y0 + CROP, x0:x0 + CROP, :3]
                del a
                np.save(SCR / 'member' / (name + '.npy'), st)
                for f in ('master.tiff', 'result.tiff'):
                    (rdir / f).unlink(missing_ok=True)
                print(name, 'ok %.0f s' % dt, flush=True)
        finally:
            RENDER_LOCK.unlink(missing_ok=True)
    print('render done', series, arm, flush=True)


def load(series, arm):
    return [np.load(SCR / 'member' / ('%s-%s-p%d.npy' % (series, arm, k)), mmap_mode='r') for k in range(GROUPS)]


def group_class(series, arm, first=0, groups=GROUPS):
    """-> per group dict(cls, reason, members, var): from the lines of its own render's log that name its frame.
    'rebuilt': the gate refused it and it was assembled from measured positions (N11); 'passed' otherwise."""
    out = []
    for k in range(first, first + groups):
        p = RES / 'member-logs' / ('%s-%s-p%d.txt' % (series, arm, k))
        lines = [l for l in (open(p, encoding='utf-8').read().split('\n') if p.exists() else []) if re.search(r'frame %d\b' % k, l)]
        d = dict(cls='passed', reason='', members=4, var=1.0)
        for l in lines:
            if 'demoted to member 1' in l:
                d['reason'] = 'whole-photosite slip' if 'parities' in l else 'local witness disagreement' if 'locally' in l else 'witness misregistered' if 'misregist' in l else l.split('member 1:')[-1].strip()[:40]
            if 'NOT assembled from measured positions' in l:
                d['cls'] = 'member 1 alone'
                d['members'] = 1
            elif 'assembled from measured positions' in l:
                d['cls'] = 'rebuilt'
                d['members'] = 1 + len(re.findall(r'm\d \(', l))
                m = re.search(r'\(([0-9.]+) x an assembled plane\)', l)
                if m:
                    d['var'] = float(m.group(1))
        if d['reason'] and d['cls'] == 'passed':
            d['cls'] = 'member 1 alone'
        out.append(d)
    return out


def pair_stats(planes, t, ch, do_reg, maxsep):
    """Pairs of one tile -> list of dict(i, j, level, raw = P as placed, reg = P after one gain and one rigid
    sub-pixel shift per tile and pair, shift, cross spectrum). Flat tiles are not registered (nothing to lock on)."""
    imgs = [np.asarray(p[t, :, :, ch], float) for p in planes]
    out = []
    for i in range(len(imgs)):
        for j in range(i + 1, min(len(imgs), i + 1 + maxsep)):
            a, b = imgs[i], imgs[j]
            ga = a[M:M + T, M:M + T].mean()
            b = b * (ga / b[M:M + T, M:M + T].mean())
            raw = power(a - b)
            dy = dx = 0.0
            reg, b2 = raw, b
            if do_reg:
                dy, dx = fz.register(a, b)
                if abs(dy) <= 1.0 and abs(dx) <= 1.0:
                    b2 = fz.shift_img(b, dy, dx)
                    reg = power(a - b2)
                else:
                    dy = dx = float('nan')
            FA = np.fft.fft2((a[M:M + T, M:M + T] - ga) * HANN)
            FB = np.fft.fft2((b2[M:M + T, M:M + T] - b2[M:M + T, M:M + T].mean()) * HANN)
            out.append(dict(i=i, j=j, level=float(ga), raw=raw, reg=reg, shift=(dy, dx), cross=(FA * np.conj(FB)).real / HSUM))
    return out


def fit_flat(samples):
    """samples: list of (level, P). -> alpha, beta, shape map (unit mean over 0.15-0.45)."""
    band = (FR >= 0.15) & (FR < 0.45)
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


def cmd_score(series, arm, groups, maxsep, first=0, label='', channels=(1, 0), iso=None):
    meta = json.load(open(RES / 'member-tiles.json'))
    planes = [np.load(SCR / 'member' / ('%s-%s-p%d.npy' % (series, arm, k)), mmap_mode='r') for k in range(first, first + groups)]
    G = group_class(series, arm, first, groups)
    cls = [g['cls'] for g in G]
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat']
    res = dict(series=series, arm=arm, first=first, groups=G, bands=BANDS, maxsep=maxsep, channels={})
    print('%s %s%s: groups %d..%d; %d textured and %d flat tiles; pairs up to %d apart' % (series, arm, label, first, first + groups - 1, len(tex), len(flat), maxsep))
    print(' gate: ' + '; '.join('%d %s%s' % (first + n, g['cls'], (' (%s, %d members, %.2f x)' % (g['reason'], g['members'], g['var'])) if g['cls'] != 'passed' else '') for n, g in enumerate(G)))
    for ch in channels:
        cname = 'RGB'[ch]
        F = {t: pair_stats(planes, t, ch, False, maxsep) for t in flat}
        X = {t: pair_stats(planes, t, ch, True, maxsep) for t in tex}
        # the sensor's part, per pair of planes (a rebuilt plane uses fewer samples and is noisier): v = a_ij L + b_ij
        # from that pair's flat tiles; one shape map (noise transfer over the frequency plane) per pair class
        pairs = sorted({(p['i'], p['j']) for t in flat for p in F[t]})
        fit, half = {}, {}
        for ij in pairs:
            sm = [(p['level'], p['raw']) for t in flat for p in F[t] if (p['i'], p['j']) == ij]
            fit[ij] = fit_flat(sm)
            half[ij] = fit_flat([(p['level'], p['raw']) for t in flat[0::2] for p in F[t] if (p['i'], p['j']) == ij])
        num = sum(band_mean(p['raw']) for t in flat[1::2] for p in F[t])
        den = sum((half[(p['i'], p['j'])][0] * p['level'] + half[(p['i'], p['j'])][1]) * band_mean(half[(p['i'], p['j'])][2]) for t in flat[1::2] for p in F[t])
        ctrl = (num / den).tolist()
        lev_f = [p['level'] for t in flat for p in F[t]]
        lev_x = [p['level'] for t in tex for p in X[t]]
        Lm = float(np.median(lev_x))
        model = None if iso is None else 2 * (0.00405 * iso) / (2 * 14848)       # pair difference, green = mean of two samples, per unit level
        vmed = {ij: fit[ij][0] * Lm + fit[ij][1] for ij in pairs}
        out = dict(flat_level=[float(min(lev_f)), float(np.median(lev_f)), float(max(lev_f))], textured_level=[float(min(lev_x)), Lm, float(max(lev_x))],
                   flat_control=ctrl, pair_noise_at_median_level={'%d-%d' % ij: vmed[ij] for ij in pairs}, model_per_level=model, classes={})
        pp = [ij for ij in pairs if cls[ij[0]] == 'passed' and cls[ij[1]] == 'passed']
        ref = float(np.median([vmed[ij] for ij in pp])) if pp else None
        print(' %s: levels flat %.3f..%.3f, textured %.3f..%.3f (median %.3f); control, the other half of the flat tiles over the fit: %s (1 expected)' % (
            cname, min(lev_f), max(lev_f), min(lev_x), max(lev_x), Lm, fz.fmt(ctrl, '%.2f')))
        if model:
            print('   flat tiles, pair noise at the median level over the two-sample sensor model (%.3g L): passed pairs %s; all pairs %.2f .. %.2f' % (
                model, ('%.2f' % (ref / (model * Lm))) if ref else 'none', min(vmed.values()) / (model * Lm), max(vmed.values()) / (model * Lm)))
        out['passed_pair_noise_over_model'] = (ref / (model * Lm)) if (ref and model) else None
        sels = [('both groups passed the gate', lambda p: cls[p['i']] == 'passed' and cls[p['j']] == 'passed'),
                ('one refused, rebuilt group', lambda p: (cls[p['i']] == 'passed') != (cls[p['j']] == 'passed')),
                ('both refused, rebuilt', lambda p: cls[p['i']] != 'passed' and cls[p['j']] != 'passed'),
                ('all pairs', lambda p: True),
                ('neighbours in time', lambda p: p['j'] - p['i'] == 1),
                ('3 or more groups apart', lambda p: p['j'] - p['i'] >= 3)]
        for name, sel in sels:
            ps = [p for t in tex for p in X[t] if sel(p)]
            if not ps:
                continue
            f = lambda p: fit[(p['i'], p['j'])]
            pred = sum((f(p)[0] * p['level'] + f(p)[1]) * band_mean(f(p)[2]) for p in ps)
            raw = sum(band_mean(p['raw']) for p in ps) / pred
            reg = sum(band_mean(p['reg']) for p in ps) / pred
            sig = sum(band_mean(p['cross']) for p in ps) / (pred / 2)        # signal power over one plane's sensor noise
            regs = {}
            for rname, mask in REGIONS.items():
                regs[rname] = float(sum(p['reg'][mask].mean() for p in ps) / sum((f(p)[0] * p['level'] + f(p)[1]) * f(p)[2][mask].mean() for p in ps))
            sh = np.array([p['shift'] for p in ps])
            okk = np.isfinite(sh[:, 0])
            noise = float(np.mean([vmed[(p['i'], p['j'])] for p in ps]) / ref) if ref else None
            out['classes'][name] = dict(pairs=len(ps), as_placed=raw.tolist(), registered=reg.tolist(), signal_over_noise=sig.tolist(), regions=regs,
                                        shift_rms=float(np.sqrt((sh[okk] ** 2).sum(1).mean())) if okk.any() else None, unregistered=int((~okk).sum()),
                                        flat_noise_over_passed_pairs=noise)
            print('   %-28s n %4d  as placed  %s   flat-tile noise %s x a passed pair' % (name, len(ps), fz.fmt(raw, '%.2f'), ('%.2f' % noise) if noise else '?'))
            print('   %-28s         registered %s   plane shift %.3f px rms; half-sampling points: %s' % (
                '', fz.fmt(reg, '%.2f'), out['classes'][name]['shift_rms'] or float('nan'), ' / '.join('%.2f' % v for v in regs.values())))
            if name == 'all pairs':
                print('   %-28s         signal over one plane noise %s' % ('', fz.fmt(sig, '%.0f')))
        res['channels'][cname] = out
    json.dump(res, open(RES / ('member-%s-%s%s.json' % (series, arm, label)), 'w'), indent=1)


def cmd_planes(series, arm, groups, first=0, ch=1, iso=None, label=''):
    """Per plane: how it was built, its sensor noise (from the flat tiles: v_i + v_j fitted to every pair), its
    transfer by band against the series' sharpest plane (from the cross spectra of the registered in-focus tiles:
    log C_ij = h_i + h_j + s), and so its noise at the sharpest plane's delivered spectrum. Then what the pair
    differences still hold beyond sensor noise and the planes' different transfers."""
    meta = json.load(open(RES / 'member-tiles.json'))
    planes = [np.load(SCR / 'member' / ('%s-%s-p%d.npy' % (series, arm, k)), mmap_mode='r') for k in range(first, first + groups)]
    G = group_class(series, arm, first, groups)
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat']
    n = groups
    F = {t: pair_stats(planes, t, ch, False, 99) for t in flat}
    X = {t: pair_stats(planes, t, ch, True, 99) for t in tex}
    pairs = sorted({(p['i'], p['j']) for t in flat for p in F[t]})
    Lm = float(np.median([p['level'] for t in tex for p in X[t]]))
    fit = {ij: fit_flat([(p['level'], p['raw']) for t in flat for p in F[t] if (p['i'], p['j']) == ij]) for ij in pairs}
    # per-plane noise by band at the median textured level: v_i + v_j = pair
    A = np.zeros((len(pairs), n))
    for r, (i, j) in enumerate(pairs):
        A[r, i] = A[r, j] = 1
    Vb = np.stack([(fit[ij][0] * Lm + fit[ij][1]) * band_mean(fit[ij][2]) for ij in pairs])           # pairs x bands
    v, *_ = np.linalg.lstsq(A, Vb, rcond=None)                                                        # planes x bands
    # per-plane transfer: log cross = h_i + h_j + s  (s absorbed: gauge max h = 0)
    C = np.stack([sum(band_mean(p['cross']) for t in tex for p in X[t] if (p['i'], p['j']) == ij) for ij in pairs])
    D = np.stack([sum(band_mean(p['reg']) for t in tex for p in X[t] if (p['i'], p['j']) == ij) for ij in pairs])
    Pn = np.stack([sum((fit[ij][0] * p['level'] + fit[ij][1]) * band_mean(fit[ij][2]) for t in tex for p in X[t] if (p['i'], p['j']) == ij) for ij in pairs])
    h, *_ = np.linalg.lstsq(A, 0.5 * np.log(np.maximum(C, 1e-30)) * 2 / 2, rcond=None)                # log C_ij = (h_i + s/2) + (h_j + s/2)
    H = np.exp(h - h.max(0)[None, :])                                                                 # amplitude transfer against the sharpest plane, per band
    model = None if iso is None else (0.00405 * iso) / (2 * 14848) * Lm                               # one plane, green = mean of two samples
    vmid = v[:, 1:5].mean(1)
    print('%s %s%s, %s: per plane (bands %s)' % (series, arm, label, 'RGB'[ch], ' / '.join('%.2f-%.2f' % b for b in BANDS[:5])))
    rows = []
    best = np.min(v[:, :5] / H[:, :5] ** 2, 0)
    for k in range(n):
        cost = (v[k, :5] / H[k, :5] ** 2) / best
        rows.append(dict(group=first + k, built=G[k]['cls'], reason=G[k]['reason'], members=G[k]['members'], noise_over_model=(float(vmid[k] / (model * band_mean(fit[pairs[0]][2])[1:5].mean())) if model else None),
                         noise_rel=float(vmid[k] / vmid.min()), transfer=H[k, :5].tolist(), cost=cost.tolist()))
        print('  group %2d  %-15s %-28s noise %.2f x the quietest plane; amplitude transfer %s; noise at the sharpest spectrum, over the best plane %s' % (
            first + k, G[k]['cls'], ('(%s, %d of 4)' % (G[k]['reason'][:14], G[k]['members'])) if G[k]['cls'] != 'passed' else '', vmid[k] / vmid.min(), fz.fmt(H[k, :5], '%.2f'), fz.fmt(cost, '%.2f')))
    # what the differences hold beyond sensor noise and the fitted transfers
    S = C / np.stack([H[i] * H[j] for i, j in pairs])
    dH = np.stack([(H[i] - H[j]) ** 2 for i, j in pairs])
    resid = (D - Pn - dH * S).sum(0) / Pn.sum(0)
    expl = (dH * S).sum(0) / Pn.sum(0)
    print('  pair differences over the pairs\' sensor noise: total %s = 1 + different transfers %s + rest %s' % (fz.fmt(D.sum(0) / Pn.sum(0), '%.2f'), fz.fmt(expl, '%.2f'), fz.fmt(resid, '%.2f')))
    if os.environ.get('MEMBER_PAIRS'):
        short = {'passed': 'A', 'rebuilt': 'R', 'member 1 alone': '1'}
        print('  per pair (A assembled by the gate, R rebuilt from measured positions, 1 member 1 alone): difference over sensor noise, 0.15-0.20 / 0.20-0.25 / 0.25-0.30 / 0.30-0.35; of which different transfers at 0.20-0.25')
        for r, (i, j) in enumerate(pairs):
            sh = np.array([p['shift'] for t in tex for p in X[t] if (p['i'], p['j']) == (i, j)])
            print('    %2d-%-2d %s%d-%s%d  %s   transfers %.2f   plane shift %.3f px rms' % (first + i, first + j, short[G[i]['cls']], G[i]['members'], short[G[j]['cls']], G[j]['members'],
                  fz.fmt(D[r, 1:5] / Pn[r, 1:5], '%.2f'), (dH[r, 2] * S[r, 2]) / Pn[r, 2], float(np.sqrt(np.nanmean((sh ** 2).sum(1))))))
    mean_cost = np.mean([r['cost'] for r in rows], 0)
    print('  mean over the planes of (noise at the sharpest spectrum over the best plane): %s' % fz.fmt(mean_cost, '%.2f'))
    json.dump(dict(series=series, arm=arm, first=first, channel='RGB'[ch], bands=BANDS[:5], planes=rows, total=(D.sum(0) / Pn.sum(0)).tolist(), transfers=expl.tolist(), rest=resid.tolist(),
                   mean_cost=mean_cost.tolist(), pairs=[dict(i=first + i, j=first + j, reading=(D[r] / Pn[r]).tolist()) for r, (i, j) in enumerate(pairs)]),
              open(RES / ('member-planes-%s-%s%s.json' % (series, arm, label)), 'w'), indent=1)


def cmd_plant(series, arm):
    meta = json.load(open(RES / 'member-tiles.json'))
    planes = load(series, arm)
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:12]
    # 1. the same render twice
    pb = SCR / 'member' / ('%s-%s-p0b.npy' % (series, arm))
    if pb.exists():
        b = np.load(pb, mmap_mode='r')
        print('same group rendered twice: max |difference| %.3g (master units; 0 expected)' % float(np.abs(np.asarray(planes[0]) - np.asarray(b)).max()))
    # 2. a planted quarter-pixel shift of one plane after the engine; 3. a planted quarter-pixel shift of the
    #    two checkerboard-neighbour parity classes (half of the green samples: one member of a group, for a green
    #    that is the mean of its two samples)
    m2 = p2 = r2 = 0
    m3 = {'band': 0, 'pred_base': 0, 'reg': 0}
    reg3 = {k: 0 for k in REGIONS}
    for t in tex:
        a = np.asarray(planes[0][t, :, :, 1], float)
        s = fz.shift_img(a, 0.0, 0.25)
        P = power(a - s)
        Fa = np.abs(np.fft.fft2((a[M:M + T, M:M + T] - a[M:M + T, M:M + T].mean()) * HANN)) ** 2 / HSUM
        pred = 4 * np.sin(np.pi * np.fft.fftfreq(T)[None, :] * 0.25) ** 2 * Fa
        dy, dx = fz.register(a, s)
        m2 = m2 + band_mean(P)
        p2 = p2 + band_mean(pred)
        r2 = r2 + band_mean(power(a - fz.shift_img(s, dy, dx)))
        yy, xx = np.indices(a.shape)
        cb = ((yy + xx) % 2) == 1
        mem = np.where(cb, 0.5 * (a + s), a)
        P3 = power(a - mem)
        dy, dx = fz.register(a, mem)
        P3r = power(a - fz.shift_img(mem, dy, dx))
        m3['band'] = m3['band'] + band_mean(P3)
        m3['pred_base'] = m3['pred_base'] + band_mean(pred) / 16
        m3['reg'] = m3['reg'] + band_mean(P3r)
        for k, mask in REGIONS.items():
            reg3[k] = reg3[k] + float(P3[mask].mean() / max(P[mask].mean(), 1e-30))
    print('planted 0.25 px shift of a plane: measured over predicted by band %s; left after registration %s of it' % (fz.fmt(m2 / p2, '%.3f'), fz.fmt(r2 / m2, '%.4f')))
    print('planted 0.25 px shift of one member (half the green samples of the checkerboard classes): in-band power over the plane-shift power %s (1/16 = 0.0625 expected for the baseband part); after registration %s of the plane-shift power' % (
        fz.fmt(m3['band'] / m2, '%.4f'), fz.fmt(m3['reg'] / m2, '%.4f')))
    print('   the same plant at the half-sampling points, over the plane-shift power there: %s' % '; '.join('%s %.3f' % (k.split(' (')[0], v / len(tex)) for k, v in reg3.items()))


def opt(name, default):
    for x in sys.argv:
        if x.startswith(name + '='):
            return x.split('=', 1)[1]
    return default


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'full':
        cmd_full(sys.argv[2], sys.argv[3])
    elif op == 'tiles':
        cmd_tiles(sys.argv[2])
    elif op == 'render':
        cmd_render(sys.argv[2], sys.argv[3], sys.argv[4], [x for x in sys.argv[5:] if '=' in x and not x.startswith('--')], '--twice0' in sys.argv, int(opt('--groups', GROUPS)), int(opt('--first', 0)))
    elif op == 'score':
        cmd_score(sys.argv[2], sys.argv[3], int(opt('--groups', GROUPS)), int(opt('--maxsep', 99)), int(opt('--first', 0)), opt('--label', ''),
                  iso=(float(opt('--iso', 0)) or None))
    elif op == 'planes':
        cmd_planes(sys.argv[2], sys.argv[3], int(opt('--groups', GROUPS)), int(opt('--first', 0)), int(opt('--channel', 1)), (float(opt('--iso', 0)) or None), opt('--label', ''))
    elif op == 'plant':
        cmd_plant(sys.argv[2], sys.argv[3])
