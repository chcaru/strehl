"""Review of the d6-gainmap build (7710e5465): the HDR side of Strehl's gain-map Web file, decoded several ways.

Inputs per picture (web/<tag>/, written by the lane's `gainmap-web` example built from 7710e5465): web-gm.avif,
web-hdr.avif (today's Web file), web-sdr.avif, and the uncoded renditions sdr.f32 (sRGB-coded) and hdr.f32 (nits,
Rec.2020) with report.json.

  python hdrside.py decode <tag>    libavif: tonemap at headroom 0, 1, 2 and the alternate's; the map's codes; the base
  python hdrside.py measure <tag>   all measures below; writes results/<tag>.json and diagnostic crops

Measures:
- under 1 nit at full headroom: deltaE ITP (BT.2124) and the error in 12-bit PQ steps (PQ was built so that a
  12-bit step is about one just-noticeable step), for the gain-map file and today's; whether the error is
  structured (contours) or grain: the rms of the signed error after a 3 px Gaussian over its raw rms (1 for
  smooth bands, small for grain);
- partial headroom (1 and 2 stops): share of lit pixels whose light leaves the interval between the SDR and the
  HDR renditions by more than 3 % and 0.05 nit; the ground's decoded code;
- viewers that differ from the specification, simulated from the file's own base, map codes and metadata:
  map gamma ignored; gain clamped at -8 stops. Control: the specification's formula against libavif's tonemap.
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np
import scipy.ndimage as ndi
from PIL import Image

S = pathlib.Path('C:/strehl-scratch/impl/review-d6c')
AV = S / 'tools' / 'libavif'
M709_TO_2020 = np.array([[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0114], [0.0164, 0.0880, 0.8956]])
R2020_TO_709 = np.linalg.inv(M709_TO_2020)
Y2020 = np.array([0.2627, 0.6780, 0.0593])


def pq_decode(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_encode(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def srgb_decode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def ictcp(nits):
    m = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
    lms = pq_encode(np.maximum(nits @ m.T, 0))
    t = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096
    return lms @ t.T


def de_itp(a, b):
    d = ictcp(a) - ictcp(b)
    return 720 * np.sqrt(d[..., 0] ** 2 + 0.25 * d[..., 1] ** 2 + d[..., 2] ** 2)


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'{cmd} -> {r.returncode}\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
    return r.stdout + r.stderr


def be(b, o, n, signed=False):
    return int.from_bytes(b[o:o + n], 'big', signed=signed)


def boxes(b, off, end):
    out = []
    while off + 8 <= end:
        size = be(b, off, 4)
        if size < 8 or off + size > end:
            raise ValueError(f'bad box at {off}')
        out.append((b[off + 4:off + 8], off + 8, off + size))
        off += size
    return out


def tmap_payload(b):
    meta = [x for x in boxes(b, 0, len(b)) if x[0] == b'meta'][0]
    kids = boxes(b, meta[1] + 4, meta[2])
    iloc = [x for x in kids if x[0] == b'iloc'][0]
    s = iloc[1]
    n = be(b, s + 6, 2)
    p = s + 8
    loc = {}
    for _ in range(n):
        loc[be(b, p, 2)] = (be(b, p + 6, 4), be(b, p + 10, 4))
        p += 14
    o, l = loc[2]
    return b[o:o + l]


def parse_meta(p):
    assert p[0] == 0
    flags = p[5]
    q = 6
    bh = be(p, q, 4) / max(be(p, q + 4, 4), 1)
    ah = be(p, q + 8, 4) / be(p, q + 12, 4)
    q += 16
    ch = []
    for _ in range(3):
        v = [be(p, q + 8 * i, 4, signed=True) / be(p, q + 8 * i + 4, 4) for i in range(5)]
        ch.append({'min': v[0], 'max': v[1], 'gamma': v[2], 'base_offset': v[3], 'alt_offset': v[4]})
        q += 40
    return {'multichannel': bool(flags & 0x80), 'use_base_colour_space': bool(flags & 0x40), 'base_headroom': bh,
            'alternate_headroom': ah, 'channels': ch, 'payload_bytes': len(p)}


def read_png(p):
    return imagecodecs.png_decode(pathlib.Path(p).read_bytes())


def decode(tag):
    d = S / 'web' / tag
    o = d / 'dec'
    o.mkdir(exist_ok=True)
    meta = parse_meta(tmap_payload((d / 'web-gm.avif').read_bytes()))
    (o / 'meta.json').write_text(json.dumps(meta, indent=1))
    for hr, name in ((0, 'h0'), (1, 'h1'), (2, 'h2'), (meta['alternate_headroom'] + 0.01, 'hfull')):
        cicp = '1/13/1' if hr == 0 else '9/16/9'
        run([AV / 'avifgainmaputil.exe', 'tonemap', d / 'web-gm.avif', o / f'{name}.png', '--headroom', round(hr, 4),
             '--cicp-output', cicp, '-d', '10' if hr else '10'])
    run([AV / 'avifgainmaputil.exe', 'extractgainmap', d / 'web-gm.avif', o / 'map.png'])
    print(tag, json.dumps(meta)[:400])


def nits_from_png(p):
    a = read_png(p)[..., :3].astype(np.float64)
    return pq_decode(a / 65535.0)


def measure(tag):
    d = S / 'web' / tag
    o = d / 'dec'
    rep = json.loads((d / 'report.json').read_text())
    W, H = rep['renditions']['width'], rep['renditions']['height']
    sdr_r = np.fromfile(d / 'sdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)
    hdr_r = np.fromfile(d / 'hdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)
    meta = json.loads((o / 'meta.json').read_text())
    Yr = hdr_r @ Y2020
    res = {'tag': tag, 'meta': meta}
    full = nits_from_png(o / 'hfull.png')
    today = pq_decode(imagecodecs.avif_decode((d / 'web-hdr.avif').read_bytes()).astype(np.float64) / 1023.0)
    # 1. under 1 nit
    sub = (Yr < 1.0) & (Yr > 0)
    blur = lambda e: ndi.gaussian_filter(e, 3)
    for name, got in (('gain-map', full), ('today', today)):
        de = de_itp(got, hdr_r)
        e12 = (pq_encode(got @ Y2020) - pq_encode(Yr)) * 4095
        e12m = np.where(sub, e12, 0)
        res[f'{name} under 1 nit'] = {
            'share_px': float(sub.mean()),
            'dE_ITP_p50_p90_p99': [float(np.percentile(de[sub], q)) for q in (50, 90, 99)],
            'pq12_steps_abs_p50_p90': [float(np.percentile(np.abs(e12[sub]), q)) for q in (50, 90)],
            'signed_error_pq12_mean': float(e12[sub].mean()),
            'structure_rms_lowpass_over_raw': float(np.sqrt((blur(e12m)[sub] ** 2).mean()) / np.sqrt((e12[sub] ** 2).mean())),
            'abs_error_nits_p50_p90': [float(np.percentile(np.abs(got @ Y2020 - Yr)[sub], q)) for q in (50, 90)],
            'rendition_level_nits_p10_p50_p90': [float(np.percentile(Yr[sub], q)) for q in (10, 50, 90)]}
    # the base's own step near black, in nits on the HDR side: one 10-bit sRGB code in the linear toe
    res['base_step_near_black_nits'] = 203.0 / 1023.0 / 12.92
    # 2. partial headroom
    s2020 = srgb_decode(sdr_r) @ M709_TO_2020.T * 203.0
    lo_env = np.minimum(s2020 @ Y2020, Yr)
    hi_env = np.maximum(s2020 @ Y2020, Yr)
    lit = hi_env > 0.5
    ground = hdr_r.max(-1) == 0
    for name in ('h1', 'h2'):
        got = nits_from_png(o / f'{name}.png') @ Y2020
        out = (got < lo_env * 0.97 - 0.05) | (got > hi_env * 1.03 + 0.05)
        res[f'partial {name}'] = {'share_lit_outside_envelope': float(out[lit].mean()),
                                  'mean_light_over_sdr': float(got[lit].mean() / (s2020 @ Y2020)[lit].mean()),
                                  'mean_light_over_hdr': float(got[lit].mean() / Yr[lit].mean()),
                                  'ground_px': int(ground.sum()),
                                  'ground_max_code10': int(round(float(pq_encode(got[ground]).max() * 1023))) if ground.any() else None}
    # 3. other viewers, simulated
    base = imagecodecs.avif_decode((d / 'web-gm.avif').read_bytes()).astype(np.float64) / 1023.0
    base2020 = srgb_decode(base) @ M709_TO_2020.T
    mp = read_png(o / 'map.png')[..., :3].astype(np.float64)
    codes = np.round(mp * 1023.0 / 65535.0) if mp.max() > 1023 else mp   # 16-bit PNG of the 10-bit codes
    u = codes / 1023.0
    ch = meta['channels']
    lo = np.array([c['min'] for c in ch])
    hi = np.array([c['max'] for c in ch])
    gam = np.array([c['gamma'] for c in ch])
    g_spec = lo + (hi - lo) * u ** (1 / gam)
    g_nogamma = lo + (hi - lo) * u
    g_clamp = np.maximum(g_spec, -8.0)
    for name, g in (('spec formula (control)', g_spec), ('gamma ignored', g_nogamma), ('gain clamped at -8 stops', g_clamp)):
        got = base2020 * np.exp2(g) * 203.0
        de = de_itp(got, hdr_r)
        r = {'light_over_hdr_rendition': float((got @ Y2020).mean() / Yr.mean()),
             'dE_ITP_p50_from_1_nit': float(np.percentile(de[Yr >= 1], 50)),
             'ground_max_nits': float((got @ Y2020)[ground].max()) if ground.any() else None,
             'ground_p99_nits': float(np.percentile((got @ Y2020)[ground], 99)) if ground.any() else None}
        if name.startswith('spec'):
            r['vs_libavif_tonemap_pq10_rms'] = float(np.sqrt(((pq_encode(got) - pq_encode(full)) * 1023) ** 2).mean())
        res[name] = r
        if name == 'gamma ignored':
            np.save(o / 'nogamma.npy', got.astype(np.float32))
    print(json.dumps(res, indent=1))
    (S / 'results').mkdir(exist_ok=True)
    (S / 'results' / f'{tag}.json').write_text(json.dumps(res, indent=1))
    # diagnostic crop: where the sub-1-nit error is largest (64 px tiles)
    de = np.where(sub, de_itp(full, hdr_r), 0)
    best = (0, 0, 0)
    for y in range(0, H - 63, 32):
        for x in range(0, W - 63, 32):
            v = float(de[y:y + 64, x:x + 64].mean())
            if v > best[0]:
                best = (v, x, y)
    x0 = int(min(max(0, best[1] - 136), W - 300))
    y0 = int(min(max(0, best[2] - 136), H - 300))

    def view(n, gain):
        lin = np.clip((n * gain / 203.0) @ R2020_TO_709.T, 0, 1)
        v = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
        return np.round(v * 255).astype(np.uint8)

    gain = 203.0   # 1 nit shown as white: a diagnostic lift of 7.7 stops, not what an eye sees
    sl = np.s_[y0:y0 + 300, x0:x0 + 300]
    parts = [view(hdr_r[sl], gain), view(full[sl], gain), view(today[sl], gain)]
    canvas = np.full((300, 3 * 306 - 6, 3), 90, np.uint8)
    for i, p in enumerate(parts):
        canvas[:, i * 306:i * 306 + 300] = p
    out = S / 'shots' / f'diag-{tag}-sub1nit-x{x0}-y{y0}-s300-rendition-gainmap-today-lift203x.png'
    out.parent.mkdir(exist_ok=True)
    Image.fromarray(canvas).save(out)
    print(out)


if __name__ == '__main__':
    {'decode': decode, 'measure': measure}[sys.argv[1]](sys.argv[2])
