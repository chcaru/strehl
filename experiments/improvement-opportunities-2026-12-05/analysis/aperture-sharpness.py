"""Is the lens sharper stopped down? Through-focus contrast of the lit body at three apertures.

  python aperture-sharpness.py <series.jsonl> <scratch> <out.json> <ref label:f> <label:f> ...

The captures are through-focus sweeps of the same 21 focus positions (5 units apart) with the
exposure time compensating the aperture (rig/extra.py sharp). Single RAWs, so the measurement uses
the two green lattices of the Bayer pattern as two pictures of the same scene, one photosite apart
on the diagonal, with independent noise.

Estimator. Per 128 x 128 tile (in green-lattice samples, 256 px of the frame), with the tile's mean
removed, a Hann window and a mask over glints: the cross-spectrum of the two green lattices,
de-phased by their known half-sample offset and summed over rings of spatial frequency. Noise is
independent between the lattices, so it averages out of the cross-spectrum (the auto-spectrum is
kept beside it to show how large the noise floor would have been). The sum is divided by the
squared mean level: contrast power. A tile's best focus is the position where the 0.06 to 0.15
cycles/px ring peaks; it must lie inside the sweep in every arm and stand at least 2x above the
tile's weakest position. Arms are compared at each one's own best focus (parabola through the log
power of the three positions around the peak), tile by tile.

The glint mask is one mask for every arm: any green photosite above 2,500 counts in any frame of
any arm, grown by 13 samples and then given a soft edge (a Gaussian of 3 samples), so that it is
below a thousandth at 4 samples from a glint. Tiles that lose more than 25 % of their weight are left
out. (The first version used a hard-edged mask grown by 4 samples and failed control 3: the holes'
edges put the same broadband power into both lattices, which no blur removes; the high rings read
0.69 to 0.77 of their power after a blur that should have left 0.0003 to 0.36.)

Frequencies within one bin of either axis are left out of every ring: on unlit ground the two
lattices share 15 to 26 % of their power there (banding along rows), against under 0.5 % elsewhere.

What can fool it: aliasing (a green lattice samples at half the photosite rate; detail above
0.25 cycles/px folds back, more of it at the wider aperture, and the de-phasing turns most first-order
aliases negative), so the top ring is given but not relied on; a change of the scene's own contrast
with the cone of light (glints are relatively brighter stopped down), limited by the mask; and the
thermal walk between arms (a few px against 512 px tiles).

Controls. (1) Ground tiles (flat, no light): the cross-spectrum must read zero against the
auto-spectrum. (2) The second wide-open sweep against the first must read 1.0 in every ring.
(3) A planted blur: the reference arm's middle frame blurred with a Gaussian of 1.0 lattice sample
must lose exp(-(2 pi f sigma)^2) of its power in each ring.

Reported per arm against the reference: the median amplitude ratio per ring (square root of the
power ratio) with its error, the ratio a perfect lens would give from diffraction alone (N = 13.1
at f/5.6, 0.55 um), the shift of best focus in lens units, and the depth of the through-focus peak
(full width at half the power of the 0.06 to 0.15 ring).
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

import raws

series, scratch, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
arms = [(a.split(':')[0], float(a.split(':')[1])) for a in sys.argv[4:]]
scratch.mkdir(parents=True, exist_ok=True)
folders = {}
for line in open(series):
    r = json.loads(line)
    if 'folder' in r:
        folders[r['label']] = pathlib.Path(r['folder'])
T, GROW, SOFT, GLINT = 128, 13, 3.0, 2500.0
EDGES = np.array([0.03, 0.06, 0.12, 0.20, 0.30, 0.40, 0.50])       # cycles per lattice sample
REF_BAND = (2, 3)                                                    # 0.12 to 0.30 per sample = 0.06 to 0.15 per px
N_WIDE, LAM, PITCH = 13.1, 0.55, 3.76


def frames_of(label):
    rows = []
    for line in open(folders[label] / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        focus = {(f['group_id'], f['member_index']): f['focus'] for f in e['data']['response']['camera_reply']['files']}
        for f in e['data']['response']['files']:
            rows.append((focus[f['group_id'], f['member_index']], f['name']))
    return sorted(rows)


def greens(label, name):
    d = raws.load(raws.restore(folders[label] / (name + '.straw'), scratch))
    (scratch / name).unlink()
    sites = [(y, x) for y in (0, 1) for x in (0, 1) if d['colours'][d['pattern'][y, x]] == 'G']
    g = np.stack([d['cfa'][y::2, x::2] for y, x in sites])
    delta = ((sites[1][0] - sites[0][0]) / 2, (sites[1][1] - sites[0][1]) / 2)
    return g, delta


# pass 1: cache the green lattices, build the glint mask
index, mask, delta = {}, None, None
for label, _ in arms:
    index[label] = frames_of(label)
    for i, (focus, name) in enumerate(index[label]):
        path = scratch / ('%s-%02d.npy' % (label, i))
        if path.exists() and delta is not None:
            g = np.load(path)
        else:
            g, delta = greens(label, name)
            np.save(path, np.clip(np.round(g), -32000, 32000).astype(np.int16))
        if mask is None:
            mask = np.zeros(g.shape[1:], bool)
        mask |= (g > GLINT).any(0)
    print('cached', label, len(index[label]), 'frames', flush=True)
mask = ndimage.binary_dilation(mask, iterations=GROW)
keep = ndimage.gaussian_filter((~mask).astype(np.float32), SOFT)
H, W = keep.shape
ny, nx = H // T, W // T
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
dephase = np.exp(2j * np.pi * (fy * delta[0] + fx * delta[1]))
ring = np.digitize(fr, EDGES) - 1
ring[(fr < EDGES[0]) | (fr >= EDGES[-1])] = -1
ring[(np.abs(fy * T) < 1.5) | (np.abs(fx * T) < 1.5)] = -1        # the two axes: row and column banding is common to both lattices
nb = len(EDGES) - 1
hann = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
masked_fraction = np.array([[1 - keep[j * T:(j + 1) * T, i * T:(i + 1) * T].mean() for i in range(nx)] for j in range(ny)])


def tile_powers(g):
    """g (2,H,W) float32 -> cross (ny,nx,nb), auto (ny,nx,nb), mean level (ny,nx)."""
    cross = np.zeros((ny, nx, nb))
    auto = np.zeros((ny, nx, nb))
    level = np.zeros((ny, nx))
    for j in range(ny):
        for i in range(nx):
            sl = (slice(j * T, (j + 1) * T), slice(i * T, (i + 1) * T))
            k = keep[sl]
            w = k * hann
            a, b = g[0][sl], g[1][sl]
            m = float(((a + b) * k).sum() / max(2 * k.sum(), 1))
            fa = np.fft.fft2((a - m) * w)
            fb = np.fft.fft2((b - m) * w)
            c = (fa * np.conj(fb) * dephase).real
            p = 0.5 * (np.abs(fa) ** 2 + np.abs(fb) ** 2)
            norm = (w ** 2).sum() * max(m, 1e-3) ** 2
            for r in range(nb):
                sel = ring == r
                cross[j, i, r] = c[sel].sum() / norm
                auto[j, i, r] = p[sel].sum() / norm
            level[j, i] = m
    return cross, auto, level


data = {}
for label, _ in arms:
    cs, au, lv = [], [], []
    for i in range(len(index[label])):
        g = np.load(scratch / ('%s-%02d.npy' % (label, i))).astype(np.float32)
        c, a, m = tile_powers(g)
        cs.append(c); au.append(a); lv.append(m)
    data[label] = {'cross': np.array(cs), 'auto': np.array(au), 'level': np.array(lv),
                   'focus': np.array([f for f, _ in index[label]], float)}
    print('measured', label, flush=True)
np.savez(scratch / 'powers.npz', masked_fraction=masked_fraction,
         **{'%s|%s' % (label, k): v for label, _ in arms for k, v in data[label].items()})


def peak(label):
    """Per tile: best focus (units), log peak power per ring, width, valid."""
    d = data[label]
    z = d['focus']
    refp = d['cross'][:, :, :, REF_BAND[0]] + d['cross'][:, :, :, REF_BAND[1]]          # F, ny, nx
    k = np.argmax(refp, 0)
    F = len(z)
    valid = (k >= 2) & (k <= F - 3) & (refp.max(0) > 2 * np.maximum(refp.min(0), 1e-12)) & (refp.max(0) > 0)
    kk = np.clip(k, 1, F - 2)
    jj, ii = np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij')

    def para(p):                                       # p: F, ny, nx positive -> log peak value, peak z, curvature
        y0, y1, y2 = [np.log(np.maximum(p[kk + o, jj, ii], 1e-30)) for o in (-1, 0, 1)]
        dz = z[1] - z[0]
        c2 = (y0 - 2 * y1 + y2) / 2
        c1 = (y2 - y0) / 2
        with np.errstate(divide='ignore', invalid='ignore'):
            off = np.where(c2 < 0, -c1 / (2 * c2), 0.0)
        off = np.clip(off, -1, 1)
        return y1 + c1 * off + c2 * off ** 2, z[kk] + off * dz, c2 / dz ** 2
    lp, zp, curv = para(refp)
    with np.errstate(divide='ignore', invalid='ignore'):
        fwhm = np.where(curv < 0, 2 * np.sqrt(np.log(2) / -curv), np.nan)
    rings = np.stack([para(np.maximum(d['cross'][:, :, :, r], 1e-30))[0] for r in range(nb)], 2)
    autos = np.stack([para(np.maximum(d['auto'][:, :, :, r], 1e-30))[0] for r in range(nb)], 2)
    return {'z': zp, 'rings': rings, 'autos': autos, 'fwhm': fwhm, 'valid': valid, 'level': d['level'][kk, jj, ii]}


def med(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 6:
        return {'n': int(len(v))}
    m = float(np.median(v))
    return {'n': int(len(v)), 'median': round(m, 4),
            'se': round(float(1.2533 * 1.4826 * np.median(np.abs(v - m)) / np.sqrt(len(v))), 4),
            'q25': round(float(np.percentile(v, 25)), 4), 'q75': round(float(np.percentile(v, 75)), 4)}


def mtf(f_px, n):
    s = np.clip(f_px / PITCH * 1000 * LAM * 1e-3 * n, 0, 1)              # f / cutoff
    return 2 / np.pi * (np.arccos(s) - s * np.sqrt(1 - s * s))


centres_px = 0.5 * (EDGES[:-1] + EDGES[1:]) / 2                          # cycles per px of the frame
res = {'rings_cycles_per_px': [[round(float(a) / 2, 3), round(float(b) / 2, 3)] for a, b in zip(EDGES[:-1], EDGES[1:])],
       'tiles': [int(ny), int(nx)], 'masked_fraction_median': round(float(np.median(masked_fraction)), 4), 'arms': {}}
pk = {label: peak(label) for label, _ in arms}
ref_label, ref_f = arms[0]
lit = data[ref_label]['level'].max(0)
ground = lit < np.percentile(lit, 15)
body = (lit > np.percentile(lit, 40)) & (masked_fraction < 0.25)
# control 1: ground tiles read zero
g_cross = data[ref_label]['cross'][:, ground][:, :, REF_BAND[0]:REF_BAND[1] + 1].sum(2)
g_auto = data[ref_label]['auto'][:, ground][:, :, REF_BAND[0]:REF_BAND[1] + 1].sum(2)
with np.errstate(divide='ignore', invalid='ignore'):
    g_ratio = (g_cross / g_auto)[np.isfinite(g_cross / g_auto)]
res['control_ground'] = {'tiles': int(ground.sum()), 'cross_over_auto_median': round(float(np.median(g_ratio)), 4),
                         'cross_over_auto_q25_q75': [round(float(v), 4) for v in np.percentile(g_ratio, [25, 75])]}
# control 3: planted blur on the reference arm's middle frame
mid = len(index[ref_label]) // 2
g = np.load(scratch / ('%s-%02d.npy' % (ref_label, mid))).astype(np.float32)
c0 = data[ref_label]['cross'][mid]
lv0 = data[ref_label]['level'][mid]
gb = np.stack([ndimage.gaussian_filter(p, 1.0, mode='nearest') for p in g])
c1, _, lv1 = tile_powers(gb)
sharp_here = body & (c0[:, :, REF_BAND[0]] > np.percentile(c0[:, :, REF_BAND[0]][body], 50))
res['control_planted_blur'] = {
    'sigma_lattice_samples': 1.0, 'tiles': int(sharp_here.sum()),
    'power_ratio_measured': [round(float(np.median((c1[:, :, r] / c0[:, :, r])[sharp_here])), 4) for r in range(nb)],
    'power_ratio_expected_at_ring_centre': [round(float(np.exp(-(2 * np.pi * 0.5 * (a + b)) ** 2)), 4) for a, b in zip(EDGES[:-1], EDGES[1:])]}
for label, fnum in arms:
    p = pk[label]
    use = body & p['valid'] & pk[ref_label]['valid']
    for other, _ in arms:
        use &= pk[other]['valid']
    amp = np.exp(0.5 * (p['rings'] - pk[ref_label]['rings']))
    n_eff = N_WIDE * fnum / 5.6
    res['arms'][label] = {
        'f_number': fnum, 'tiles_used': int(use.sum()),
        'level_ratio': med((p['level'] / pk[ref_label]['level'])[use]),
        'amplitude_ratio_by_ring': [med(amp[:, :, r][use]) for r in range(nb)],
        'diffraction_only_ratio_by_ring': [round(float(mtf(c, n_eff) / mtf(c, N_WIDE * ref_f / 5.6)), 3) for c in centres_px],
        'noise_share_of_auto_power_by_ring': [round(float(np.median((1 - np.exp(p['rings'] - p['autos']))[:, :, r][use])), 3) for r in range(nb)],
        'best_focus_shift_units': med((p['z'] - pk[ref_label]['z'])[use]),
        'through_focus_fwhm_units': med(p['fwhm'][use]),
        'own_valid_tiles': int((body & p['valid']).sum()),
        'pair_valid_tiles': int((body & p['valid'] & pk[ref_label]['valid']).sum()),
        'amplitude_ratio_by_ring_pair_valid': [med(amp[:, :, r][body & p['valid'] & pk[ref_label]['valid']]) for r in range(nb)],
        'best_focus_shift_units_pair_valid': med((p['z'] - pk[ref_label]['z'])[body & p['valid'] & pk[ref_label]['valid']]),
        'through_focus_fwhm_units_own_valid': med(p['fwhm'][body & p['valid']])}
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
# the cached lattices are left in the scratch folder for a re-run
