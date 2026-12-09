"""Review lane, phase 2 batch 2: where on the SUBJECT does STREHL_RESTORE_NOISE_GATE=on take back the
restoration's increment, and is what it takes texture or noise?

  python gate_probe.py <noR master> <def master> <gate master> <out.json> <label> [<crop dir>]

Masters: full-resolution linear BT.709 (--linear-master) of the same capture, same build, arms
STREHL_OPTICAL_RESTORE=off (fold only), default, STREHL_RESTORE_NOISE_GATE=on.
Per 64 px tile, green channel (the gate's weights are per channel; green carries the detail):
  inc_def = def - noR, inc_gate = gate - noR (restoration's increments), high-passed (x - Gaussian 4 px)
  kept = sum(hp(inc_gate)^2) / sum(hp(inc_def)^2)   share of the restoration's increment power kept
  texture = rms of hp(noR) over the tile / the lower envelope (p5) of the same over tiles at the
            same level (about 1 = as smooth as the smoothest tiles at that light, i.e. noise;
            >> 1 = texture). Biased low where a level bin holds only textured tiles.
  level = tile mean green / the frame's p99.9 green
Subject tiles: level over 2 % (lit, well above the ground; the ground is 0.02-0.08 % of white).
Ground tiles: level under 0.2 % and texture computed from them (median = 1 by construction).
Reported: kept on ground tiles; on DIM tiles (level 0.2-2 %: dark subject and defocus), with the
dim tiles of texture > 2 and their kept (crops: the 2 textured dim tiles with the lowest kept); kept on subject tiles by texture tercile; the subject tiles with
texture > 2 (structure over twice the ground's noise texture) and kept < 0.5 (the gate removed over
half the increment power) are the CANDIDATES for removed real texture; their share of subject tiles.
Crops (native 256 px, same display transform per crop: sqrt of green / the crop's noR p99.5,
x255): noR | def | gate | (def - gate) x8 + 128 for the 3 candidate tiles with the most texture and
the 1 subject tile with the lowest kept.
Control (asserted, synthetic): a tile whose increment is unchanged reads kept 1; a tile whose
increment is zeroed reads 0; white noise reads texture ~1 against itself.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

T = 64


def hp(x):
    return x - ndi.gaussian_filter(x, 4)


def tile_stats(n, d, g):
    a, b, c = hp(d - n), hp(g - n), hp(n)
    H, W = n.shape
    th, tw = H // T, W // T

    def tsum(x):
        return x[:th * T, :tw * T].reshape(th, T, tw, T).sum((1, 3))
    ea, eb = tsum(a * a), tsum(b * b)
    kept = eb / np.maximum(ea, 1e-30)
    tex = np.sqrt(tsum(c * c) / (T * T))
    lvl = tsum(n) / (T * T)
    return kept, tex, lvl, ea


rng = np.random.default_rng(3)
n0 = rng.normal(1, 0.01, (256, 256)).astype(np.float32)
d0 = n0 + rng.normal(0, 0.01, n0.shape).astype(np.float32)
k, tx, _, _ = tile_stats(n0, d0, d0)
assert np.allclose(k, 1)
k, _, _, _ = tile_stats(n0, d0, n0)
assert np.allclose(k, 0)

pn, pd, pg, out, label = sys.argv[1:6]
crops = sys.argv[6] if len(sys.argv) > 6 else None
mn, md, mg = (tifffile.memmap(p) for p in (pn, pd, pg))
H, W = mn.shape[:2]
K, X, L, E = [], [], [], []
rows = []
for y0 in range(0, H - T + 1, 1024):
    y1 = min(H, y0 + 1024)
    y1 = y0 + (y1 - y0) // T * T
    n, d, g = (np.asarray(m[y0:y1, :, 1], np.float32) for m in (mn, md, mg))
    k, tx, lv, ea = tile_stats(n, d, g)
    K.append(k); X.append(tx); L.append(lv); E.append(ea)
K, X, L, E = (np.concatenate(v, 0) for v in (K, X, L, E))
white = float(np.percentile(np.asarray(mn[::8, ::8, 1]), 99.9))
lev = L / white
ground = lev < 0.002
subject = lev > 0.02
gtex = float(np.median(X[ground])) if ground.any() else float('nan')
# noise floor by level: shot noise makes lit smooth tiles rougher than the ground, so texture is read
# against the lower envelope (5th percentile of hp rms) of tiles at the same level (log bins of 0.25
# decade with >= 20 tiles; interpolated in log level; the ground's median below the first bin)
lg = np.log10(np.maximum(lev, 1e-6))
edges = np.arange(np.floor(lg.min() * 4) / 4, lg.max() + 0.25, 0.25)
cx, ev = [], []
for a, b in zip(edges[:-1], edges[1:]):
    m = (lg >= a) & (lg < b)
    if m.sum() >= 20:
        cx.append(float(np.median(lg[m]))); ev.append(float(np.percentile(X[m], 5)))
floor = np.interp(lg, cx, ev) if cx else np.full_like(X, gtex)
tex = X / np.maximum(floor, 1e-12)
rec = {'envelope_log_level': cx, 'envelope_hp_rms': ev, 'label': label, 'tiles': int(K.size), 'white_green': white, 'ground_tiles': int(ground.sum()),
       'subject_tiles': int(subject.sum()),
       'kept_ground_median': float(np.median(K[ground])) if ground.any() else None}
st = tex[subject]
q = np.percentile(st, [33.3, 66.7])
for name, sel in [('low', st <= q[0]), ('mid', (st > q[0]) & (st <= q[1])), ('high', st > q[1])]:
    kk = K[subject][sel]
    rec[f'subject_texture_{name}'] = {'tiles': int(sel.sum()), 'texture_median': float(np.median(st[sel])),
                                      'kept_p10_p50_p90': [float(np.percentile(kk, p)) for p in (10, 50, 90)],
                                      'kept_power_weighted': float((K[subject][sel] * E[subject][sel]).sum() / E[subject][sel].sum())}
dim = (lev >= 0.002) & (lev <= 0.02)  # dim subject and defocus (the weevil's bare dark cuticle)
dt = tex[dim]
rec['dim'] = {'tiles': int(dim.sum()), 'kept_p10_p50_p90': [float(np.percentile(K[dim], p)) for p in (10, 50, 90)],
              'kept_power_weighted': float((K[dim] * E[dim]).sum() / E[dim].sum()),
              'texture_gt2_tiles': int((dt > 2).sum()),
              'texture_gt2_kept_p50': float(np.median(K[dim][dt > 2])) if (dt > 2).any() else None,
              'texture_gt2_kept_lt05_tiles': int(((dt > 2) & (K[dim] < 0.5)).sum())}
cand = subject & (tex > 2) & (K < 0.5)
dcand = dim & (tex > 2)
rec['candidates'] = {'tiles': int(cand.sum()), 'share_of_subject': float(cand.sum() / max(subject.sum(), 1))}
rec['subject_kept_power_weighted'] = float((K[subject] * E[subject]).sum() / E[subject].sum())
if crops:
    from PIL import Image
    cd = pathlib.Path(crops)
    cd.mkdir(parents=True, exist_ok=True)
    tw = W // T
    picks = []
    ci = np.flatnonzero(cand.ravel())
    for i in ci[np.argsort(tex.ravel()[ci])[::-1][:3]]:
        picks.append(('cand', i))
    si = np.flatnonzero(subject.ravel())
    picks.append(('lowkept', si[np.argmin(K.ravel()[si])]))
    di = np.flatnonzero(dcand.ravel())
    for i in di[np.argsort(K.ravel()[di])][:2]:
        picks.append(('dimtex', i))
    for name, i in picks:
        ty, tx_ = divmod(int(i), tw)
        cx, cy = tx_ * T + T // 2, ty * T + T // 2
        x0, y0 = int(np.clip(cx - 128, 0, W - 256)), int(np.clip(cy - 128, 0, H - 256))
        n, d, g = (np.asarray(m[y0:y0 + 256, x0:x0 + 256, 1], np.float32) for m in (mn, md, mg))
        s = np.percentile(n, 99.5)
        disp = [np.clip(np.sqrt(np.clip(v / s, 0, 1)) * 255, 0, 255) for v in (n, d, g)]
        diff = np.clip((d - g) / s * 255 * 8 + 128, 0, 255)
        gap = np.full((256, 4), 255.0)
        row = np.concatenate([disp[0], gap, disp[1], gap, disp[2], gap, diff], 1).astype(np.uint8)
        fn = cd / f'{label}-gate-{name}-x{x0}-y{y0}-noR-def-gate-diffx8.png'
        Image.fromarray(row).save(fn)
        rec.setdefault('crops', []).append({'file': str(fn), 'tile_kept': float(K.ravel()[i]),
                                            'tile_texture': float(tex.ravel()[i]), 'tile_level': float(lev.ravel()[i])})
print(json.dumps(rec), flush=True)
p = pathlib.Path(out)
allr = json.loads(p.read_text()) if p.exists() else {}
allr[label] = rec
p.write_text(json.dumps(allr, indent=1))
