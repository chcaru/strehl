"""Lane step-gap: thin structures as segments; perpendicular profiles, fits and the averaged line-spread transfer.

Library and CLI:
  python -I seg.py measure <structures.json> <out.json> <ref tag> <tag> [<tag> ...]

structures.json: {name: {"seg": [y0, x0, y1, x1] in the dense render's pixels, "sign": +1 bright line / -1 dark line,
"kind": "seta" | "crack" | ..., "over": "ground" | "body"}}.

Per render X (green channel, divided by its exposure ratio to the reference from its geometry file):
1. Placement: the segment is moved by X's affine field (geom/<X>.geom.json, render(p + s) = ref(p)) at its centre,
   then refined by phase correlation of a 128 px window about the centre against the reference render (upsample 20).
2. Profiles: at every 1 px along the segment, the profile across it from -H to +H (H = 14 px), sampled by cubic
   interpolation (scipy map_coordinates, order 3), multiplied by the sign (so every line is bright).
3. Fits: thin.fit_profile with half-width 7 on each profile: Gaussian plus linear background; FWHM, amplitude,
   integral. Profiles are matched across renders by their index along the segment; ratios use the profiles every
   listed render kept. 95 % bootstrap over profiles.
4. Line-spread transfer: each profile is resampled about its own fitted centre on the reference's fit, smoothed along
   the segment (quadratic in arc length) and ALL profiles averaged over the segment (noise and the body's texture fall
   by about the square root of the number of profiles); the averaged profile is also fitted (FWHM, amplitude); a linear background taken from |offset| over 9 px is removed, and the DFT amplitude of the
   averaged profile (Hann window, 64-point zero-pad) is read at 0.05, 0.10, 0.15, 0.20, 0.25 and 0.30 cycles/px.
   The ratio X over reference per frequency is the structure's transfer. Its noise floor: the same transfer computed
   with the reference's profiles split into even and odd profiles (half each), reported as the even/odd spread.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import map_coordinates
from skimage.registration import phase_cross_correlation

sys.path.insert(0, 'C:/strehl-scratch/impl/step-gap/scripts')
from thin import fit_profile, geom, shift_at  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/step-gap')
H = 14
FREQS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]


def sample(img, seg, H=H, centres=None, shift=(0.0, 0.0)):
    y0, x0, y1, x1 = seg
    L = float(np.hypot(y1 - y0, x1 - x0))
    n = int(L)
    ty, tx = (y1 - y0) / L, (x1 - x0) / L
    ny, nx = -tx, ty
    t = np.arange(n, dtype=np.float64)
    o = np.arange(-H, H + 1, dtype=np.float64)
    c = np.zeros(n) if centres is None else centres
    yy = y0 + shift[0] + t[:, None] * ty + (o[None, :] + c[:, None]) * ny
    xx = x0 + shift[1] + t[:, None] * tx + (o[None, :] + c[:, None]) * nx
    return map_coordinates(img, [yy, xx], order=3, mode='nearest')


def placement(img, ref_img, g, seg):
    y0, x0, y1, x1 = seg
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    sy, sx = shift_at(g, cy, cx)
    iy, ix = int(round(cy + sy)), int(round(cx + sx))
    a = ref_img[int(cy) - 64:int(cy) + 64, int(cx) - 64:int(cx) + 64]
    b = img[iy - 64:iy + 64, ix - 64:ix + 64]
    s, _, _ = phase_cross_correlation(a - a.mean(), b - b.mean(), upsample_factor=20, normalization=None)
    return (iy - int(cy) - s[0], ix - int(cx) - s[1])


def fits_of(prof):
    return [fit_profile(p.astype(np.float64), 7) for p in prof]


def lsf_amp(avg):
    o = np.arange(-H, H + 1)
    bg = np.abs(o) > 9
    k = np.polyfit(o[bg], avg[bg], 1)
    v = (avg - np.polyval(k, o)) * np.hanning(len(o))
    f = np.abs(np.fft.rfft(v, 64))
    fr = np.fft.rfftfreq(64)
    return np.interp(FREQS, fr, f)


def measure(spec_path, out_path, ref, *tags):
    spec = json.loads(pathlib.Path(spec_path).read_text())
    load = lambda t: tifffile.imread(str(SCR / 'out' / t / 'master.tiff'), maxworkers=4)
    rm = load(ref)
    ref_img = rm[..., 1].astype(np.float32)
    del rm
    data = {}
    for t in (ref,) + tags:
        if t == ref:
            img, g = ref_img, None
        else:
            m = load(t)
            g = geom(t)
            img = (m[..., 1].astype(np.float32) / np.float32(g['scale'][1]))
            del m
        data[t] = {}
        for name, s in spec.items():
            sh = (0.0, 0.0) if t == ref else placement(img, ref_img, g, s['seg'])
            prof = s['sign'] * sample(img, s['seg'], shift=sh)
            data[t][name] = dict(shift=[float(v) for v in sh], prof=prof, fits=fits_of(prof))
    out = {}
    rng = np.random.default_rng(1)
    for name, s in spec.items():
        fr = data[ref][name]['fits']
        ok = [i for i in range(len(fr)) if all(data[t][name]['fits'][i] for t in (ref,) + tags)]
        o = dict(seg=s['seg'], sign=s['sign'], kind=s.get('kind'), over=s.get('over'), profiles=len(fr),
                 kept=len(ok), renders={})
        if len(ok) < 8:
            out[name] = o
            print('== %s: only %d profiles fit in every render' % (name, len(ok)))
            continue
        # centre line from the reference's fits, smoothed (quadratic in arc length)
        idx = np.array(ok)
        mc = np.array([fr[i]['m'] for i in ok]) + 0.0
        kq = np.polyfit(idx, mc, 2)
        centres = np.polyval(kq, np.arange(len(fr)))
        o['centres'] = centres.tolist()
        for t in (ref,) + tags:
            d = data[t][name]
            f = [d['fits'][i] for i in ok]
            fw = np.array([q['fwhm'] for q in f])
            am = np.array([q['amp'] for q in f])
            it = np.array([q['integral'] for q in f])
            # averaged LSF about the reference's centre line, in this render's own placement
            img_prof = d['prof']
            # re-sample centred: shift each profile by the centre offset (cubic, along the profile axis)
            oo = np.arange(-H, H + 1, dtype=np.float64)
            cen = np.array([np.interp(oo + c, np.arange(-H, H + 1), p) for p, c in zip(img_prof, centres)])
            avg = cen.mean(0)
            amp = lsf_amp(avg)
            ev = lsf_amp(cen[0::2].mean(0))
            od = lsf_amp(cen[1::2].mean(0))
            fa_ = fit_profile(avg.astype(np.float64), 9)
            fe_ = fit_profile(cen[0::2].mean(0).astype(np.float64), 9)
            fo_ = fit_profile(cen[1::2].mean(0).astype(np.float64), 9)
            r = dict(shift=d['shift'], fwhm=float(np.median(fw)), amp=float(np.median(am)),
                     integral=float(np.median(it)), lsf=amp.tolist(), lsf_even_over_odd=(ev / od).tolist(),
                     avg_fwhm=fa_['fwhm'] if fa_ else None, avg_amp=fa_['amp'] if fa_ else None,
                     avg_fwhm_even_over_odd=(fe_['fwhm'] / fo_['fwhm']) if (fe_ and fo_) else None)
            if t != ref:
                fa = [data[ref][name]['fits'][i] for i in ok]
                rf = fw / np.array([q['fwhm'] for q in fa])
                ra = am / np.array([q['amp'] for q in fa])
                ri = it / np.array([q['integral'] for q in fa])
                boot = lambda v: [float(np.percentile([np.median(v[rng.integers(0, len(v), len(v))])
                                                       for _ in range(1000)], q)) for q in (2.5, 97.5)]
                ra_ = o['renders'][ref]
                r.update(avg_fwhm_ratio=(r['avg_fwhm'] / ra_['avg_fwhm']) if (r['avg_fwhm'] and ra_['avg_fwhm']) else None,
                         avg_amp_ratio=(r['avg_amp'] / ra_['avg_amp']) if (r['avg_amp'] and ra_['avg_amp']) else None)
                r.update(fwhm_ratio=float(np.median(rf)), fwhm_ci=boot(rf), amp_ratio=float(np.median(ra)),
                         amp_ci=boot(ra), integral_ratio=float(np.median(ri)),
                         transfer=(amp / np.array(o['renders'][ref]['lsf'])).tolist())
            o['renders'][t] = r
        out[name] = o
        rr = o['renders'][ref]
        print('== %s (%s over %s) kept %d of %d; ref fwhm %.2f px, averaged %s (even/odd %s); ref even/odd LSF %s' % (
            name, s.get('kind'), s.get('over'), len(ok), len(fr), rr['fwhm'],
            '-' if rr['avg_fwhm'] is None else '%.2f' % rr['avg_fwhm'],
            '-' if rr['avg_fwhm_even_over_odd'] is None else '%.3f' % rr['avg_fwhm_even_over_odd'],
            ' '.join('%.3f' % v for v in rr['lsf_even_over_odd'])))
        for t in tags:
            r = o['renders'][t]
            print('  %-10s fwhm %.3f [%.3f, %.3f] amp %.3f [%.3f, %.3f] integral %.3f | averaged fwhm %s amp %s | T at %s: %s' % (
                t, r['fwhm_ratio'], *r['fwhm_ci'], r['amp_ratio'], *r['amp_ci'], r['integral_ratio'],
                '-' if r['avg_fwhm_ratio'] is None else '%.3f' % r['avg_fwhm_ratio'],
                '-' if r['avg_amp_ratio'] is None else '%.3f' % r['avg_amp_ratio'],
                '/'.join('%.2f' % v for v in FREQS), ' '.join('%.3f' % v for v in r['transfer'])))
    pathlib.Path(out_path).write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'measure':
        measure(*sys.argv[2:])
