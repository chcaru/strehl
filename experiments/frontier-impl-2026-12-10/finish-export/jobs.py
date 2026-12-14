"""Write the job lists d5-export runs (lane finish-export).

  python jobs.py <out-dir>

identity.json: every export format the product offers, reduced and full size, for the byte-identity
check (run with the build before the change and after it, the switch unset, and full-size with it on).
measure.json: the reduced copies measured against the full-size picture (SDR 16-bit PNG, lossless;
HDR AVIF at quality 100), run with the switch unset and with `linear-first`.
full.json: the full-size references (unchanged by the switch).
"""
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
SHARP = {'amount': 0.5, 'radius_px': 0.8, 'threshold': 0.016}


def s(fmt, space, hdr=False, edge=None, filt='mitchell', sharpen=None, quality=100, speed=10):
    d = {'format': fmt, 'color_space': space, 'hdr': hdr, 'quality': quality, 'speed': speed}
    if edge:
        d['resize'] = {'long_edge': edge, 'filter': filt}
    if sharpen:
        d['sharpen'] = sharpen
    return d


identity = [
    {'name': 'r-avif-sdr', 'settings': s('avif', 'srgb', edge=2546, quality=90)},
    {'name': 'r-avif-hdr-sh', 'settings': s('avif', 'rec2020', True, 2546, sharpen=SHARP)},
    {'name': 'r-tiff-p3', 'settings': s('tiff', 'display_p3', edge=2546)},
    {'name': 'r-png-sh', 'settings': s('png', 'srgb', edge=1188, sharpen=SHARP)},
    {'name': 'r-jpeg', 'settings': s('jpeg', 'srgb', edge=2546, quality=90)},
    {'name': 'r-tiff-l3', 'settings': s('tiff', 'srgb', edge=2546, filt='lanczos3')},
    {'name': 'f-tiff-p3', 'settings': s('tiff', 'display_p3')},
    {'name': 'f-png-sh', 'settings': s('png', 'srgb', sharpen=SHARP)},
]
measure = [
    {'name': 's2546', 'settings': s('png', 'srgb', edge=2546)},
    {'name': 's2546-sh', 'settings': s('png', 'srgb', edge=2546, sharpen=SHARP)},
    {'name': 's1188', 'settings': s('png', 'srgb', edge=1188)},
    {'name': 's2376', 'settings': s('png', 'srgb', edge=2376)},
    {'name': 'h2546', 'settings': s('avif', 'rec2020', True, 2546)},
    {'name': 'h1188', 'settings': s('avif', 'rec2020', True, 1188)},
]
full = [
    {'name': 'full-s', 'settings': s('png', 'srgb')},
    {'name': 'full-h', 'settings': s('avif', 'rec2020', True)},
]
for name, jobs in (('identity', identity), ('measure', measure), ('full', full)):
    (out / (name + '.json')).write_text(json.dumps(jobs, indent=1))
print('wrote', out)
