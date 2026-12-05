"""The rig's motion during one readout, read row by row from glints at one focus position.

  python row-trace.py measure <series.jsonl> <scratch> <label> ...     centroids -> <scratch>/<label>-cen.npz
  python row-trace.py analyse <scratch> <out.json> <label> ...

Every exposure of this session used the electronic shutter (EXIF ShutterCount stays at 2 across all
of them), so a row is exposed later the further down the frame it is. Many exposures of one focus
position at 1/30 s (rig/extra.py shutterab) then hold, in the glints' displacement against row, the
motion of the picture during the readout: one sample of the motion's time trace per row, each
averaged over the 1/30 s exposure.

Per label: each glint's rest position is its median over the exposures after each exposure's common
shift is removed (so the slow walk and, in a four-shot group, the one-photosite steps drop out). A
glint's displacement from rest is then binned by row (the trace) and, as the control, by column (no
time runs along a column, so the same statistic there is the estimator's floor).

Reported, in y and in x, by row and by column:
  trace_rms        rms over bins and exposures of the bin means, the bins' own standard errors taken
                   out in quadrature: the motion's rms inside one readout, about that readout's mean,
                   as far as a 1/30 s exposure passes it. A lower bound on the motion's total rms.
  linear_share     the part of that variance a straight line in row explains.
  spectrum         mean squared amplitude of a sinusoid fitted per exposure at 0.5 to 12 cycles per
                   frame height, the same fit on row-shuffled glints subtracted (noise).
Planted control: on row-shuffled displacements (noise kept, structure destroyed) a sinusoid of 0.2 px
at 3 cycles per frame height with a random phase per exposure is added; trace_rms must read 0.14 and
the spectrum must peak at 3.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

import raws

spec = importlib.util.spec_from_file_location('gt', pathlib.Path(__file__).with_name('glint-track.py'))
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)
HALF, YY, XX = gt.HALF, gt.YY, gt.XX
BINS = 16
KS = [0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8, 10, 12]


def frames_of(src):
    rows = []
    for line in open(src / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        for f in e['data']['response']['files']:
            rows.append({'name': f['name'], 'group': f['group_id'], 'member': f['member_index'], 'members': f['members'],
                         'ordinal': e['data']['ordinal'], 'unix_ms': e['unix_ms']})
    rows.sort(key=lambda r: (r['ordinal'], r['member']))
    return rows


def measure(series, scratch, labels):
    folders = {}
    for line in open(series):
        r = json.loads(line)
        if 'folder' in r:
            folders[r['label']] = pathlib.Path(r['folder'])
    seeds = None
    for label in labels:
        src = folders[label]
        rows = frames_of(src)
        cen, oks = [], []
        for j, r in enumerate(rows):
            arw = raws.restore(src / (r['name'] + '.straw'), scratch)
            d = raws.load(arw)
            arw.unlink()
            if seeds is None:                                   # one seed list for every label: the same glints
                k = np.array([1, 2, 1], np.float32) / 4
                lum = ndimage.convolve1d(ndimage.convolve1d(d['cfa'], k, axis=0, mode='nearest'), k, axis=1, mode='nearest')
                sm = ndimage.gaussian_filter(lum, 1.0)
                ys, xs = np.nonzero((sm == ndimage.maximum_filter(sm, size=9)) & (sm > 120))
                H, W = lum.shape
                inside = (ys > 40) & (ys < H - 40) & (xs > 40) & (xs < W - 40)
                ys, xs = ys[inside], xs[inside]
                pk = sm[ys, xs]
                pts = np.stack([ys, xs], 1)
                iso = np.ones(len(ys), bool)
                for a, nbr in enumerate(cKDTree(pts).query_ball_point(pts, 12)):
                    for b in nbr:
                        if b != a and pk[b] > 0.25 * pk[a]:
                            iso[a] = False
                            break
                seeds = pts[iso][np.argsort(-pk[iso])][:5000]
                iy, ix = seeds[:, 0], seeds[:, 1]
                n = len(seeds)
                letter = np.array([[d['colours'][d['pattern'][y, x]] for x in (0, 1)] for y in (0, 1)])
                col = letter[(iy[:, None, None] + YY[None].astype(int)) % 2, (ix[:, None, None] + XX[None].astype(int)) % 2]
                green, red = col == 'G', col == 'R'
                v = np.stack([d['cfa'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
                bg = np.array([np.median(v[a][gt.RING & green[a]]) for a in range(n)], np.float32)
                v = v - bg[:, None, None]
                rr = np.hypot(YY, XX)[None] < 6
                ar = (v * (red & rr)).sum((1, 2)) / np.maximum((red & rr).sum((1, 2)), 1)
                ag = (v * (green & rr)).sum((1, 2)) / np.maximum((green & rr).sum((1, 2)), 1)
                ratio = np.where(ag > 5, ar / np.maximum(ag, 1e-3), np.nan)
                usable = np.isfinite(ratio) & (ratio > 0.08)
                wsites = green | (red & usable[:, None, None])
                print('seeds', n, 'usable', int(usable.sum()), flush=True)
            v = np.stack([d['cfa'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
            clip = np.stack([d['clip'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)]).any((1, 2))
            bg = np.array([np.median(v[a][gt.RING & green[a]]) for a in range(n)], np.float32)
            v = v - bg[:, None, None]
            vn = np.where(red, v / np.where(usable, ratio, 1)[:, None, None], v)
            c1, C1, S1, ok1 = gt.adaptive(vn, wsites, np.zeros(n, np.float32), np.zeros(n, np.float32))
            size = 0.5 * (C1[:, 0] + C1[:, 1])
            cen.append(c1.astype(np.float64))
            oks.append(ok1 & ~clip & usable & (size > 0.5) & (size < 10))
            del d
            if j % 10 == 0:
                print(label, 'frame', j, 'of', len(rows), 'glints ok', int(oks[-1].sum()), flush=True)
        np.savez(scratch / (label + '-cen.npz'), cen=np.array(cen), ok=np.array(oks), iy=iy, ix=ix, H=H, W=W,
                 unix_ms=np.array([r['unix_ms'] for r in rows], float), member=np.array([r['member'] for r in rows]),
                 group=np.array([r['group'] for r in rows]))
        print(label, 'saved', flush=True)


def binned(d, pos, ok):
    """d (n,), pos (n,) in 0..1 -> bin means, their standard errors and the bins' mean positions. The bins hold
    equal numbers of the glints in use (the glints do not cover the frame evenly), so they are not equal in time."""
    p = pos[ok]
    edges = np.quantile(p, np.linspace(0, 1, BINS + 1))
    idx = np.clip(np.searchsorted(edges, pos, side='right') - 1, 0, BINS - 1)
    means, ses, centres = np.full(BINS, np.nan), np.full(BINS, np.nan), np.full(BINS, np.nan)
    for b in range(BINS):
        m = ok & (idx == b)
        v = d[m]
        if len(v) >= 8:
            good = np.abs(v - np.median(v)) < 5 * 1.4826 * np.median(np.abs(v - np.median(v))) + 1e-6
            means[b], ses[b], centres[b] = v[good].mean(), v[good].std(ddof=1) / np.sqrt(good.sum()), pos[m][good].mean()
    return means, ses, centres


def sinus(d, pos, ok):
    out = []
    p, v = pos[ok], d[ok]
    for k in KS:
        A = np.stack([np.ones_like(p), np.sin(2 * np.pi * k * p), np.cos(2 * np.pi * k * p)], 1)
        c, *_ = np.linalg.lstsq(A, v, rcond=None)
        out.append(c[1] ** 2 + c[2] ** 2)
    return np.array(out)


def analyse_one(disp, ok, ypos, xpos, rng, plant=None):
    """disp (F,n,2), ok (F,n). -> dict"""
    F = disp.shape[0]
    res = {}
    for axis, name in ((0, 'y'), (1, 'x')):
        for pos, along in ((ypos, 'by_row'), (xpos, 'by_column')):
            power, lin, total, spec_real, spec_null = [], [], [], [], []
            for j in range(F):
                d = disp[j, :, axis]
                m, s, centre = binned(d, pos, ok[j])
                good = np.isfinite(m)
                if good.sum() < BINS - 3:
                    continue
                mm = m[good] - np.average(m[good], weights=1 / s[good] ** 2)
                power.append(np.mean(mm ** 2) - np.mean(s[good] ** 2))
                centre = centre[good]
                A = np.stack([np.ones_like(centre), centre], 1)
                c, *_ = np.linalg.lstsq(A, mm, rcond=None)
                lin.append(np.mean((A @ c) ** 2))
                total.append(np.mean(mm ** 2))
                spec_real.append(sinus(d, pos, ok[j]))
                spec_null.append(sinus(d, rng.permutation(pos), ok[j]))
            if not power:
                continue
            sr, sn = np.mean(spec_real, 0), np.mean(spec_null, 0)
            res['%s_%s' % (name, along)] = {
                'exposures': len(power),
                'trace_rms': round(float(np.sqrt(max(np.mean(power), 0))), 3),
                'trace_rms_error': round(float(np.std(power) / np.sqrt(len(power)) / (2 * np.sqrt(max(np.mean(power), 1e-6)))), 3),
                'linear_share': round(float(np.sum(lin) / np.sum(total)), 2),
                'spectrum_cycles': KS,
                'spectrum_amplitude_rms': [round(float(np.sqrt(max(a - b, 0) / 2)), 3) for a, b in zip(sr, sn)],
                'spectrum_noise_rms': [round(float(np.sqrt(b / 2)), 3) for b in sn]}
    return res


def analyse(scratch, out, labels):
    rng = np.random.default_rng(11)
    res = {}
    for label in labels:
        z = np.load(scratch / (label + '-cen.npz'))
        cen, ok, iy, ix, H, W = z['cen'], z['ok'], z['iy'], z['ix'], int(z['H']), int(z['W'])
        F, n = ok.shape
        base = cen[0]
        common = np.array([np.median((cen[j] - base)[ok[j] & ok[0]], 0) for j in range(F)])
        rel = cen - base[None] - common[:, None, :]
        rel[~ok] = np.nan
        often = ok.sum(0) >= 0.8 * F
        rest = np.nanmedian(rel[:, often], 0)
        disp = np.full((F, n, 2), np.nan)
        disp[:, often] = rel[:, often] - rest[None]
        okk = ok & often[None] & np.isfinite(disp).all(2) & (np.abs(disp) < 1.5).all(2)
        ypos, xpos = iy / H, ix / W
        r = analyse_one(np.nan_to_num(disp), okk, ypos, xpos, rng)
        # planted control: shuffle rows per exposure (kills row structure, keeps noise), add 0.2 px at 3 cycles
        pd = np.nan_to_num(disp).copy()
        py = np.empty((F, n))
        for j in range(F):
            perm = rng.permutation(n)
            pd[j] = pd[j][perm]
            py[j] = ypos
        okp = np.array([okk[j][rng.permutation(n)] if False else okk[j] for j in range(F)])
        shuffled = np.zeros_like(pd)
        for j in range(F):
            idx = np.nonzero(okk[j])[0]
            perm = rng.permutation(idx)
            shuffled[j, idx] = np.nan_to_num(disp)[j, perm]
        null = analyse_one(shuffled, okk, ypos, xpos, rng)
        planted = shuffled.copy()
        for j in range(F):
            planted[j, :, 0] += 0.2 * np.sin(2 * np.pi * 3 * ypos + rng.uniform(0, 2 * np.pi))
        plant = analyse_one(planted, okk, ypos, xpos, rng)
        t = (z['unix_ms'] - z['unix_ms'][0]) / 1000
        res[label] = {'exposures': int(F), 'glints_used_median': int(np.median(okk.sum(1))), 'seconds': round(float(t[-1]), 1),
                      'rows_covered_fraction_of_frame': [round(float(v), 3) for v in np.percentile(ypos[often], [2, 98])],
                      'columns_covered_fraction_of_frame': [round(float(v), 3) for v in np.percentile(xpos[often], [2, 98])],
                      'common_shift_rms_about_a_line': [round(float(np.std(common[:, a] - np.polyval(np.polyfit(t, common[:, a], 1), t))), 3) for a in (0, 1)],
                      'single_glint_noise_px': [round(float(1.4826 * np.nanmedian(np.abs(disp[..., a][okk]))), 3) for a in (0, 1)],
                      'measured': r,
                      'control_rows_shuffled': {k: {'trace_rms': v['trace_rms'], 'linear_share': v['linear_share']} for k, v in null.items()},
                      'control_planted_0.2px_3_cycles': {'y_by_row_trace_rms (expect 0.141)': plant['y_by_row']['trace_rms'],
                                                         'spectrum_amplitude_rms': plant['y_by_row']['spectrum_amplitude_rms'],
                                                         'x_by_row_trace_rms (expect 0)': plant['x_by_row']['trace_rms']}}
        print(label, json.dumps(res[label])[:3000], flush=True)
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'measure':
        s = pathlib.Path(sys.argv[3])
        s.mkdir(parents=True, exist_ok=True)
        measure(sys.argv[2], s, sys.argv[4:])
    else:
        analyse(pathlib.Path(sys.argv[2]), sys.argv[3], sys.argv[4:])
