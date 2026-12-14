"""Review of the d6-gainmap round 3 (53f19a312): the round-3 Web files measured as the build review measured
round 2. Needs `python hdrside.py decode <tag>` first (libavif tonemap at 0, 1, 2 and full headroom; map codes).

Per picture:
- HDR side at full headroom (libavif), against the HDR rendition, deltaE ITP median / p90 by band of the rendition's
  luminance (under 1 nit, 1 to 203, above 203), for the gain-map file and today's HDR Web file;
- SDR side: the gain-map file's primary image against the plain SDR export (libavif decodes; max abs code);
- readers simulated on the file's own base, map codes and metadata: as specified (offsets applied; control against
  libavif), offsets ignored, gamma ignored, the map ignored (the base at 203 nits);
- partial headroom 1 and 2 stops: share of lit pixels outside the SDR-HDR interval; the ground's largest code;
- the owner page's "darkest place" windows (x, y, 400 px) against the 400 px window where the gain-map file's
  under-1-nit error is largest (mean deltaE ITP over the window's under-1-nit pixels, windows with at least 20 %
  such pixels, stride 50 px).

  python round3.py <tag>
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/review-d6c/scripts')
from hdrside import M709_TO_2020, Y2020, de_itp, nits_from_png, pq_decode, pq_encode, read_png, srgb_decode  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/review-d6c')
PAGE = {'harl': (350, 0), 'moth': (650, 1100), 'scarab': (1800, 700)}
tag = sys.argv[1]
d = S / 'web' / tag
o = d / 'dec'
rep = json.loads((d / 'report.json').read_text())
W, H = rep['renditions']['width'], rep['renditions']['height']
sdr_r = np.fromfile(d / 'sdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)
hdr_r = np.fromfile(d / 'hdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)
meta = json.loads((o / 'meta.json').read_text())
Yr = hdr_r @ Y2020
bands = {'under 1 nit': (Yr < 1) & (Yr > 0), '1 to 203 nits': (Yr >= 1) & (Yr < 203), 'above 203 nits': Yr >= 203}
ground = hdr_r.max(-1) == 0
res = {'tag': tag, 'meta': meta}
full = nits_from_png(o / 'hfull.png')
today = pq_decode(imagecodecs.avif_decode((d / 'web-hdr.avif').read_bytes()).astype(np.float64) / 1023.0)
de_full = de_itp(full, hdr_r)
for name, got, de in (('gain-map (libavif)', full, de_full), ('today', today, de_itp(today, hdr_r))):
    r = {}
    for b, m in bands.items():
        if m.sum() >= 50:
            r[b] = [round(float(np.percentile(de[m], q)), 2) for q in (50, 90)] + [int(m.sum())]
    r['ground_max_code10'] = int(round(float(pq_encode(got[ground]).max() * 1023))) if ground.any() else None
    res[name] = r
gm_base = imagecodecs.avif_decode((d / 'web-gm.avif').read_bytes())
sdr_dec = imagecodecs.avif_decode((d / 'web-sdr.avif').read_bytes())
res['sdr side: gain-map primary vs SDR export, max abs code (10-bit)'] = int(np.abs(gm_base.astype(int) - sdr_dec.astype(int)).max())
base = srgb_decode(gm_base.astype(np.float64) / 1023.0) @ M709_TO_2020.T
mp = read_png(o / 'map.png')[..., :3].astype(np.float64)
codes = np.round(mp * 1023.0 / 65535.0) if mp.max() > 1023 else mp
ch = meta['channels']
lo = np.array([c['min'] for c in ch])
hi = np.array([c['max'] for c in ch])
gam = np.array([c['gamma'] for c in ch])
bo = np.array([c['base_offset'] for c in ch])
ao = np.array([c['alt_offset'] for c in ch])
u = codes / 1023.0
g_spec = lo + (hi - lo) * u ** (1 / gam)
g_nog = lo + (hi - lo) * u
readers = {
    'as specified': np.maximum((base + bo) * np.exp2(g_spec) - ao, 0) * 203.0,
    'offsets ignored': base * np.exp2(g_spec) * 203.0,
    'gamma ignored': np.maximum((base + bo) * np.exp2(g_nog) - ao, 0) * 203.0,
    'map ignored (base only)': base * 203.0,
}
for name, got in readers.items():
    de = de_itp(got, hdr_r)
    r = {'light_over_hdr': round(float((got @ Y2020).mean() / Yr.mean()), 4)}
    for b, m in bands.items():
        if m.sum() >= 50:
            r[b] = round(float(np.percentile(de[m], 50)), 2)
    r['ground_max_nits'] = float((got @ Y2020)[ground].max()) if ground.any() else None
    if name == 'as specified':
        r['vs_libavif_pq10_rms'] = round(float(np.sqrt((((pq_encode(got) - pq_encode(full)) * 1023) ** 2).mean())), 3)
    res['reader: ' + name] = r
s2020 = srgb_decode(sdr_r) @ M709_TO_2020.T * 203.0
lo_env, hi_env = np.minimum(s2020 @ Y2020, Yr), np.maximum(s2020 @ Y2020, Yr)
lit = hi_env > 0.5
for name in ('h1', 'h2'):
    got = nits_from_png(o / f'{name}.png')
    gy = got @ Y2020
    out = (gy < lo_env * 0.97 - 0.05) | (gy > hi_env * 1.03 + 0.05)
    res[f'partial {name}'] = {'share_lit_outside': float(out[lit].mean()),
                              'ground_max_code10': int(round(float(pq_encode(got[ground]).max() * 1023))) if ground.any() else None}
sub = bands['under 1 nit']
best = (0.0, 0, 0)
for y in range(0, H - 399, 50):
    for x in range(0, W - 399, 50):
        m = sub[y:y + 400, x:x + 400]
        if m.mean() >= 0.2:
            v = float(de_full[y:y + 400, x:x + 400][m].mean())
            if v > best[0]:
                best = (v, x, y)
px, py = PAGE[tag]
m = sub[py:py + 400, px:px + 400]
res['owner page window'] = {'x': px, 'y': py, 'share_under_1_nit': float(m.mean()),
                            'mean_dE_ITP_under_1_nit': float(de_full[py:py + 400, px:px + 400][m].mean()) if m.any() else None,
                            'median_level_nits': float(np.median(Yr[py:py + 400, px:px + 400]))}
res['largest-error window'] = {'x': best[1], 'y': best[2], 'mean_dE_ITP_under_1_nit': best[0],
                               'share_under_1_nit': float(sub[best[2]:best[2] + 400, best[1]:best[1] + 400].mean())}
print(json.dumps(res, indent=1))
(S / 'results').mkdir(exist_ok=True)
(S / 'results' / f'round3-{tag}.json').write_text(json.dumps(res, indent=1))
