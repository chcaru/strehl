"""Review of lane finish-export (D5): today's and the new reduced copies against
independent references, by zone.

  python analyse.py <ref-dir> <today-dir> <new-dir> <out.json>

<ref-dir> is written by `review-tests.rs::review_reference` (2546 px):
  sdr-scene / hdr-scene     the post-neighbourhood scene-linear master averaged over each reduced
                            pixel's exact footprint, then developed (the root's reference);
  sdr-display / hdr-display the full-size developed picture averaged over the same footprint in
                            display light (the full picture as it looks when shown smaller);
  sdr-tent / hdr-tent       the lane's develop_reduced alone (no compensation, hold or sharpening);
  fp-max / fp-min / fp-std  per reduced pixel, the full-size display-linear luminance's footprint
                            max and min, and the footprint std of its sRGB-coded luma.
<today-dir>, <new-dir>: the product's exports at 2546 px (s2546.png, s2546-sh.png, h2546.avif and,
when present, web.avif and j2546-sh.jpg), switch unset and STREHL_RESIZE_ORDER=linear-first.

Zones (reduced pixels; from the full-size footprint and the scene reference):
  ground   footprint exactly black at full size (fp-max == 0)
  glint    footprint holds a pixel at display-linear luminance >= 0.6 (coded about 0.8)
  dark / mid / bright   the rest of the subject by the scene reference's coded luma (< 0.15,
           < 0.5, >= 0.5)
  texture  subject (not glint) pixels whose footprint std is in the top tenth
  rim      subject pixels within 2 px of the ground (silhouette edges, hairs, legs)
  band     ground pixels within 16 px of the subject
SDR errors are in 8-bit code units of sRGB-coded luminance; HDR errors in 10-bit PQ code units of
luminance. Signed bias and mean absolute error per zone, per copy, against each reference.
"""
import json
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
from scipy import ndimage

ref_dir, today_dir, new_dir = (pathlib.Path(a) for a in sys.argv[1:4])
out_path = pathlib.Path(sys.argv[4])
meta = json.loads((ref_dir / 'meta.json').read_text())
W, H = meta['width'], meta['height']


def srgb_decode(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb_encode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055)


M1, M2, C1, C2, C3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875


def pq_decode(e):
    p = np.power(np.clip(e, 0, 1), 1 / M2)
    return 10000.0 * np.power(np.maximum(p - C1, 0) / (C2 - C3 * p), 1 / M1)


def pq_encode(n):
    y = np.power(np.clip(n, 0, 10000) / 10000.0, M1)
    return np.power((C1 + C2 * y) / (1 + C3 * y), M2)


def ref(name):
    return np.fromfile(ref_dir / f'{name}.f32', np.float32).reshape(H, W, -1).squeeze()


def png16(path):
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    assert a is not None and a.dtype == np.uint16, path
    return a[..., ::-1].astype(np.float32) / 65535.0


def jpeg8(path):
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    return a[..., ::-1].astype(np.float32) / 255.0, a[..., ::-1]


def avif(path):
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    assert a.dtype == np.uint16, a.dtype
    return a[..., :3].astype(np.float32) / 1023.0, a[..., :3]


def sdr_y(coded):
    lin = srgb_decode(coded)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def hdr_y(nits):
    return 0.2627 * nits[..., 0] + 0.6780 * nits[..., 1] + 0.0593 * nits[..., 2]


fpmax, fpmin, fpstd = ref('fp-max'), ref('fp-min'), ref('fp-std')
scene_s = ref('sdr-scene')
ground = fpmax == 0
glint = fpmax >= 0.6
subject = ~ground
body = subject & ~glint
lref = srgb_encode(sdr_y(scene_s))
zones = {
    'ground': ground,
    'glint': glint,
    'dark': body & (lref < 0.15),
    'mid': body & (lref >= 0.15) & (lref < 0.5),
    'bright': body & (lref >= 0.5),
}
thr = np.percentile(fpstd[body], 90) if body.any() else 1.0
zones['texture'] = body & (fpstd >= thr)
near_ground = ndimage.binary_dilation(ground, iterations=2)
zones['rim'] = subject & near_ground
near_subject = ndimage.binary_dilation(subject, iterations=16)
zones['band'] = ground & near_subject
counts = {k: int(v.sum()) for k, v in zones.items()}

result = {'size': [W, H], 'zones': counts, 'texture_std_threshold': float(thr)}

# SDR: coded luma; HDR: PQ-coded luma.
refs_sdr = {k: srgb_encode(sdr_y(ref(f'sdr-{k}'))) for k in ('scene', 'display', 'tent')}
refs_hdr_nits = {k: ref(f'hdr-{k}') for k in ('scene', 'display', 'tent')}
refs_hdr = {k: pq_encode(hdr_y(v)) for k, v in refs_hdr_nits.items()}

copies = {}
for arm, d in (('today', today_dir), ('new', new_dir)):
    for f in ('s2546', 's2546-sh'):
        p = d / f'{f}.png'
        if p.exists():
            copies[(arm, f)] = ('sdr', png16(p))
    for f in ('h2546', 'web'):
        p = d / f'{f}.avif'
        if p.exists():
            copies[(arm, f)] = ('hdr', avif(p)[0])
    p = d / 'j2546-sh.jpg'
    if p.exists():
        copies[(arm, 'j2546-sh')] = ('sdr8', jpeg8(p)[0])


def highpass_rms(l, mask):
    hp = l - ndimage.gaussian_filter(l, 1.5)
    return float(np.sqrt(np.mean(hp[mask] ** 2))) if mask.any() else float('nan')


def chroma(lin):
    mx = lin.max(axis=-1)
    mn = lin.min(axis=-1)
    return np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-9), 0)


errors = {}
for (arm, f), (kind, img) in copies.items():
    if kind in ('sdr', 'sdr8'):
        l = srgb_encode(sdr_y(img))
        rr, unit = refs_sdr, 255.0
        lin = srgb_decode(img)
        ref_lin = srgb_decode(scene_s)
    else:
        nits = pq_decode(img)
        l = pq_encode(hdr_y(nits))
        rr, unit = refs_hdr, 1023.0
        lin = nits
        ref_lin = refs_hdr_nits['scene']
    e = {}
    for rname, r in rr.items():
        for z, m in zones.items():
            if not m.any():
                continue
            d = (l - r)[m] * unit
            e[f'{rname}:{z}'] = [round(float(d.mean()), 3), round(float(np.abs(d).mean()), 3)]
    hp_ref = highpass_rms(rr['scene'], zones['texture'])
    e['texture_highpass_ratio_vs_scene'] = round(highpass_rms(l, zones['texture']) / hp_ref, 4)
    e['rim_highpass_ratio_vs_scene'] = round(highpass_rms(l, zones['rim']) / highpass_rms(rr['scene'], zones['rim']), 4)
    cm = zones['mid'] | zones['bright']
    e['chroma_mid_bright_vs_scene'] = round(float((chroma(lin) - chroma(ref_lin))[cm].mean()), 5)
    e['chroma_texture_vs_scene'] = round(float((chroma(lin) - chroma(ref_lin))[zones['texture']].mean()), 5)
    errors[f'{arm}:{f}'] = e
for rname in ('display', 'tent'):
    e = {}
    for z, m in zones.items():
        if m.any():
            d = (refs_sdr[rname] - refs_sdr['scene'])[m] * 255
            e[f'sdr:{z}'] = [round(float(d.mean()), 3), round(float(np.abs(d).mean()), 3)]
            d = (refs_hdr[rname] - refs_hdr['scene'])[m] * 1023
            e[f'hdr:{z}'] = [round(float(d.mean()), 3), round(float(np.abs(d).mean()), 3)]
    e['texture_highpass_ratio_vs_scene'] = round(highpass_rms(refs_sdr[rname], zones['texture']) / highpass_rms(refs_sdr['scene'], zones['texture']), 4)
    errors[f'ref-{rname}'] = e
result['errors'] = errors

# Glint peaks: the 200 reduced pixels with the brightest footprints (one per
# 5 x 5), read as the largest luminance in the 3 x 3 round each.
peakmask = (fpmax == ndimage.maximum_filter(fpmax, size=5)) & glint
ys, xs = np.nonzero(peakmask)
order = np.argsort(fpmax[ys, xs])[::-1][:200]
ys, xs = ys[order], xs[order]


def peaks(y):
    return ndimage.maximum_filter(y, size=3, mode='nearest')[ys, xs]


pk = {}
if len(ys):
    for rname in ('scene', 'display', 'tent'):
        pk[f'ref-{rname}:sdr'] = float(np.median(peaks(sdr_y(ref(f'sdr-{rname}')))))
        pk[f'ref-{rname}:hdr'] = float(np.median(peaks(hdr_y(refs_hdr_nits[rname]))))
    for (arm, f), (kind, img) in copies.items():
        y = sdr_y(img) if kind in ('sdr', 'sdr8') else hdr_y(pq_decode(img))
        pk[f'{arm}:{f}'] = float(np.median(peaks(y)))
    pk['footprint_max_median'] = float(np.median(fpmax[ys, xs]))
result['glint_peaks_median'] = {k: round(v, 4) for k, v in pk.items()}
result['glint_count'] = int(len(ys))

# Brightness: mean display-linear luminance (the full-size mean equals the
# display reference's mean: a normalised box keeps the mean), mean coded luma,
# and mean CIE L* over the subject.


def lstar(y):
    return np.where(y > (6 / 29) ** 3, 116 * np.cbrt(y) - 16, y * (29 / 3) ** 3)


bright = {}
full_mean = float(sdr_y(ref('sdr-display')).mean())
for name, img in [('ref-scene', scene_s), ('ref-display', ref('sdr-display'))] + [
        (f'{a}:{f}', v[1]) for (a, f), v in copies.items() if v[0] == 'sdr']:
    y = sdr_y(img)
    bright[name] = {
        'mean_light_vs_full': round(float(y.mean()) / full_mean, 4),
        'mean_coded_luma': round(float(srgb_encode(y).mean()), 5),
        'mean_Lstar_subject': round(float(lstar(y)[subject].mean()), 3),
        'mean_Lstar_bright_and_glint': round(float(lstar(y)[zones['bright'] | glint].mean()), 3) if (zones['bright'] | glint).any() else None,
    }
result['brightness'] = bright

# The ground: values rung into the exactly black ground, per format.
gr = {}
for (arm, f), (kind, img) in copies.items():
    if kind == 'sdr':
        codes = np.round(img * 65535).astype(np.int64)
    elif kind == 'sdr8':
        codes = np.round(img * 255).astype(np.int64)
    else:
        codes = np.round(img * 1023).astype(np.int64)
    band = zones['band']
    lit = (codes.max(axis=-1) > 0) & band
    g = {'band_lit': int(lit.sum()), 'band_px': int(band.sum()),
         'band_max_code': int(codes.max(axis=-1)[band].max()) if band.any() else 0}
    g['ground_lit_all'] = int(((codes.max(axis=-1) > 0) & ground).sum())
    if kind == 'hdr':
        nits = hdr_y(pq_decode(img))
        g['band_max_nits'] = float(nits[band].max()) if band.any() else 0.0
    # Lit pixels by distance from the subject (1, 2, 3, 4+ px).
    dist = ndimage.distance_transform_cdt(ground, metric='chessboard')
    g['lit_by_distance'] = [int((lit & (dist == k)).sum()) for k in (1, 2, 3)] + [int((lit & (dist >= 4)).sum())]
    gr[f'{arm}:{f}'] = g
result['ground'] = gr

out_path.write_text(json.dumps(result, indent=1))
print(json.dumps({'zones': counts, 'glint_peaks_median': result['glint_peaks_median']}, indent=1))
for k, e in errors.items():
    print(k, {z: v for z, v in e.items() if z.startswith('scene:') or z.startswith('sdr:') or z.startswith('hdr:') or 'ratio' in z or 'chroma' in z})
for k, v in bright.items():
    print('brightness', k, v)
for k, v in gr.items():
    print('ground', k, v)
