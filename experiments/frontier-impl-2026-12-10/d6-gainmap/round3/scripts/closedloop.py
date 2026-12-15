"""Lane d6-gainmap, round 3: can the map correct the base's own coding error in the deep shadows, and at what
size? A closed loop, outside the product: the base as a decoder sees it (libavif decodes the gain-map file's
primary image, which is the SDR export), the map computed against that, quantised to 10 bits (gamma 1, the
design's ranges), coded by libavif's aom at several qualities (a stand-in: Strehl's coder is rav1e) with the
identity matrix, decoded again, applied; the HDR side measured as roundtrip.py does.

  python closedloop.py <design-dir, e.g. d1-harl>
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import roundtrip as R  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
AV = S / 'tools' / 'libavif-1.4.2'
M709_TO_2020 = np.array([[0.627404, 0.329283, 0.043313], [0.069097, 0.919540, 0.011363],
                         [0.016391, 0.088013, 0.895596]])
LEVELS = 1023
OFFSETS = (1 / 64, 1 / 1024, 1 / 4096, 1 / 16384)
QUALITIES = (100, 99, 95, 90)


def srgb_decode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def channel_range(lo, hi):
    lo, hi = min(lo, 0.0), max(hi, 0.0)
    if hi - lo < 1e-6:
        return 0.0, 1.0
    k = round(-lo / (hi - lo) * LEVELS)
    step = max(-lo / k if k else 0, hi / (LEVELS - k) if k < LEVELS else 0)
    return -k * step, (LEVELS - k) * step


def main(name):
    d = S / 'web' / name
    info = json.loads((d / 'report.json').read_text())
    w, h = info['renditions']['width'], info['renditions']['height']
    ref = np.fromfile(d / 'hdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
    subprocess.run([str(AV / 'avifdec.exe'), '-d', '16', str(d / 'web-sdr.avif'), str(d / 'cl-base.png')],
                   capture_output=True, check=True)
    base = imagecodecs.png_decode((d / 'cl-base.png').read_bytes())[..., :3].astype(np.float64) / 65535
    s = srgb_decode(base) @ M709_TO_2020.T
    hh = ref / 203.0
    res = {'name': name}
    for k in OFFSETS:
        g = np.log2((hh + k) / (np.maximum(s, 0) + k))
        g = np.maximum(g, -8.0)
        ground = hh <= 0
        codes = np.zeros_like(g)
        ranges = []
        for c in range(3):
            gc = g[..., c]
            ok = ~ground[..., c]
            lo, hi = gc[ok].min(), gc[ok].max()
            if ground[..., c].any():
                lo = min(lo, -6.0)
            mn, mx = channel_range(lo, hi)
            ranges.append((mn, mx))
            codes[..., c] = np.where(ok, np.clip(np.round((gc - mn) / (mx - mn) * LEVELS), 0, LEVELS), 0)
        png = d / 'cl-map.png'
        png.write_bytes(imagecodecs.png_encode((codes.astype(np.uint16) << 6)))
        for q in QUALITIES:
            out = d / f'cl-map-q{q}.avif'
            subprocess.run([str(AV / 'avifenc.exe'), '--cicp', '2/2/0', '-r', 'full', '-y', '444', '-d', '10', '-q',
                            str(q), '-s', '6', '-j', 'all', str(png), str(out)], capture_output=True, check=True)
            dec = imagecodecs.avif_decode(out.read_bytes()).astype(np.float64)
            if dec.max() > 1023:
                dec = dec / 64
            gd = np.stack([ranges[c][0] + (ranges[c][1] - ranges[c][0]) * dec[..., c] / LEVELS for c in range(3)], -1)
            got = np.maximum((np.maximum(s, 0) + k) * np.exp2(gd) - k, 0) * 203.0
            m = R.hdr_measure(got, ref)
            key = f'offset {"2^-14 (as 0)" if k == 1 / 16384 else "1/%d" % round(1 / k)}, map q{q}'
            res[key] = {'map_bytes_aom': out.stat().st_size, 'ground': R.ground(got, ref),
                        **{b: {'dE_p50': v['dE_ITP_p50_p99'][0], 'dE_p90': v['dE_ITP_p90'],
                               'pq12_median': v['pq12_lum_err_median_abs'], 'bias': v['pq12_lum_err_signed_mean'],
                               'structure': v['structure_lowpass_rms_over_rms']} for b, v in m.items()}}
            print(name, key, json.dumps(res[key]), flush=True)
    (S / 'results' / f'closedloop-{name}.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
