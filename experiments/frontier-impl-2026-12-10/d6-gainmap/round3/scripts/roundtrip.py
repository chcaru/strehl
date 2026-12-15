"""Lane d6-gainmap, Strehl's gain-map writer: the round trip through independent decoders (libavif 1.4.2's
`avifgainmaputil` and `avifdec`, and libavif 1.4.0 inside imagecodecs), on the output of
crates/strehl-edit/examples/gainmap-web.rs for one picture.

  python roundtrip.py <tag>          reads web/<tag>/{web-hdr,web-sdr,web-gm}.avif, sdr.f32, hdr.f32

- metadata: `avifgainmaputil printmetadata` parses Strehl's `tmap` item.
- base: the gain-map file's primary image against the plain SDR AVIF export (decoded arrays equal?) and against
  the uncoded SDR rendition (8-bit codes, the lane's SDR measure).
- HDR side: `avifgainmaputil tonemap` at the file's alternate headroom (PQ, Rec.2020, 16-bit PNG) against the
  uncoded HDR rendition, with the review's measure (deltaE ITP, BT.2124, by the rendition's luminance;
  reviews/d6-gainmap/scripts/errmap.py, same formulas); today's HDR Web file decoded the same way is the bar.
- the ground: where the HDR rendition is black (all three channels 0), the decoded PQ codes and nits, both files.
- malformed: the file cut in half, and with its `tmap` version byte set to 1; libavif's answers.
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
AV = S / 'tools' / 'libavif-1.4.2'
Y2020 = np.array([0.2627, 0.6780, 0.0593])
R2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])


def pq_decode(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_encode(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def ictcp(nits):
    m = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
    lms = pq_encode(np.maximum(nits @ m.T, 0))
    t = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096
    return lms @ t.T


def de_itp(a, b):
    d = ictcp(a) - ictcp(b)
    return 720 * np.sqrt(d[..., 0] ** 2 + 0.25 * d[..., 1] ** 2 + d[..., 2] ** 2)


def srgb_decode(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def run(cmd, log):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    with open(log, 'a', encoding='utf-8') as f:
        f.write(' '.join(str(c) for c in cmd) + f'\nexit {r.returncode}\n{r.stdout[-2000:]}{r.stderr[-2000:]}\n\n')
    return r


def hdr_measure(got, ref):
    Yr = ref @ Y2020
    e = np.abs(pq_encode(got) - pq_encode(ref)).max(-1) * 1023
    de = de_itp(got, ref)
    # luminance error in 12-bit PQ steps, and how much of it is structure (a 9 px box low-pass of the error
    # over its raw rms: grain tends to 0, blotches towards 1); the review's measures of the deep shadows
    import scipy.ndimage as ndi
    e12 = (pq_encode(np.maximum(got @ Y2020, 0)) - pq_encode(np.maximum(Yr, 0))) * 4095
    lp = ndi.uniform_filter(e12, 9)
    out = {}
    for lo, hi, lab in ((0, 1, 'under 1 nit'), (1, 203, '1 to 203 nits'), (203, 1e9, 'above 203 nits')):
        m = (Yr >= lo) & (Yr < hi)
        if m.any():
            out[lab] = {'share_px': float(m.mean()),
                        'dE_ITP_p50_p99': [float(np.percentile(de[m], 50)), float(np.percentile(de[m], 99))],
                        'dE_ITP_p90': float(np.percentile(de[m], 90)),
                        'pq12_lum_err_median_abs': float(np.median(np.abs(e12[m]))),
                        'pq12_lum_err_signed_mean': float(e12[m].mean()),
                        'structure_lowpass_rms_over_rms': float(np.sqrt((lp[m] ** 2).mean()) / max(np.sqrt((e12[m] ** 2).mean()), 1e-12)),
                        'pq10_max_channel_err_p50_p99': [float(np.percentile(e[m], 50)), float(np.percentile(e[m], 99))],
                        'light_ratio': float((got @ Y2020)[m].mean() / max(Yr[m].mean(), 1e-12))}
    return out


def ground(got, ref):
    g = (ref == 0).all(-1)
    if not g.any():
        return {'share': 0.0}
    codes = np.round(pq_encode(got[g]) * 1023)
    return {'share': float(g.mean()), 'max_pq10_code': int(codes.max()), 'mean_pq10_code': float(codes.mean()),
            'max_nits': float(got[g].max()), 'share_nonzero_code': float((codes.max(-1) > 0).mean()),
            'pixels_over_0.01_nits': int((got[g].max(-1) > 0.01).sum())}


def main(tag):
    d = S / 'web' / tag
    log = d / 'roundtrip.log'
    if log.exists():
        log.unlink()
    info = json.loads((d / 'report.json').read_text())
    w, h = info['renditions']['width'], info['renditions']['height']
    sdr = np.fromfile(d / 'sdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
    ref = np.fromfile(d / 'hdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
    res = {'tag': tag, 'size': [w, h]}
    gm, plain, today = d / 'web-gm.avif', d / 'web-sdr.avif', d / 'web-hdr.avif'
    r = run([AV / 'avifgainmaputil.exe', 'printmetadata', gm], log)
    res['printmetadata_exit'] = r.returncode
    res['printmetadata'] = r.stdout.strip().splitlines()
    alt = None
    for line in r.stdout.splitlines():
        if 'alternate headroom' in line.lower():
            alt = float(line.split(':', 1)[1].split()[0])
    res['alternate_headroom'] = alt
    # base
    b_gm = imagecodecs.avif_decode(gm.read_bytes())
    b_plain = imagecodecs.avif_decode(plain.read_bytes())
    res['base_equals_plain_sdr_export_decode'] = bool(b_gm.shape == b_plain.shape and np.array_equal(b_gm, b_plain))
    r = run([AV / 'avifdec.exe', '-d', '16', gm, d / 'dec-base.png'], log)
    res['avifdec_exit'] = r.returncode
    base16 = imagecodecs.png_decode((d / 'dec-base.png').read_bytes())[..., :3].astype(np.float64) / 65535
    ref8 = np.round(np.clip(sdr, 0, 1) * 255)
    got8 = np.round(base16 * 255)
    diff = np.abs(got8 - ref8)
    Ys = srgb_decode(np.clip(sdr, 0, 1)) @ np.array([0.2126, 0.7152, 0.0722])
    Yg = srgb_decode(base16) @ np.array([0.2126, 0.7152, 0.0722])
    res['base_vs_sdr_rendition_8bit'] = {'mean_abs': float(diff.mean()), 'max_abs': float(diff.max()),
                                        'p999': float(np.percentile(diff.max(-1), 99.9)),
                                        'light_ratio': float(Yg.mean() / Ys.mean())}
    # HDR side
    tm = d / 'dec-hfull.png'
    r = run([AV / 'avifgainmaputil.exe', 'tonemap', gm, tm, '--headroom', alt if alt else 2.3, '--cicp-output',
             '9/16/9', '-d', '10'], log)
    res['tonemap_exit'] = r.returncode
    a = imagecodecs.png_decode(tm.read_bytes())[..., :3].astype(np.float64)
    got = pq_decode(a / 65535.0)
    res['gain_map_hdr_side'] = hdr_measure(got, ref)
    res['gain_map_ground'] = ground(got, ref)
    t = pq_decode(imagecodecs.avif_decode(today.read_bytes()).astype(np.float64) / 1023.0)
    res['today_hdr_file'] = hdr_measure(t, ref)
    res['today_ground'] = ground(t, ref)
    # headroom 0: libavif's SDR view of the file is the base
    tm0 = d / 'dec-h0.png'
    run([AV / 'avifgainmaputil.exe', 'tonemap', gm, tm0, '--headroom', 0, '--cicp-output', '1/13/1', '-d', '8'], log)
    a0 = imagecodecs.png_decode(tm0.read_bytes())[..., :3].astype(np.float64)
    res['tonemap_h0_vs_sdr_rendition_8bit_mean_abs'] = float(np.abs(a0 - ref8).mean())
    # malformed
    raw = gm.read_bytes()
    cut = d / 'malformed-cut.avif'
    cut.write_bytes(raw[: len(raw) // 2])
    r = run([AV / 'avifdec.exe', cut, d / 'malformed-cut.png'], log)
    res['malformed_cut_avifdec_exit'] = r.returncode
    res['malformed_cut_avifdec_says'] = (r.stdout + r.stderr).strip().splitlines()[-1:]
    # tmap version 1: the tmap item's payload is the 142 bytes after the base in mdat (item order 1, 2, 3, 4)
    import importlib.util
    spec = importlib.util.spec_from_file_location('boxdump', S / 'scripts' / 'boxdump.py')
    bd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bd)
    dump = bd.dump(str(gm))
    res['boxdump'] = dump.splitlines()
    loc = [l for l in dump.splitlines() if l.strip().startswith('item 2 construction')][0]
    off = int(loc.split('[(')[1].split(',')[0])
    bad = bytearray(raw)
    bad[off] = 1
    v1 = d / 'malformed-tmap-v1.avif'
    v1.write_bytes(bytes(bad))
    r = run([AV / 'avifgainmaputil.exe', 'printmetadata', v1], log)
    res['malformed_tmap_v1_printmetadata_exit'] = r.returncode
    res['malformed_tmap_v1_says'] = (r.stdout + r.stderr).strip().splitlines()[-2:]
    r = run([AV / 'avifdec.exe', v1, d / 'malformed-v1.png'], log)
    res['malformed_tmap_v1_avifdec_exit'] = r.returncode
    (S / 'results').mkdir(exist_ok=True)
    (S / 'results' / f'roundtrip-{tag}.json').write_text(json.dumps(res, indent=1))
    short = {k: v for k, v in res.items() if k not in ('boxdump', 'printmetadata')}
    print(json.dumps(short, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
