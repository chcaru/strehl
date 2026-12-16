"""Lane relief: the build's Relief 1.00 against the picture the owner approved (screen-rest's matched panel).

  python refcmp.py <tag> <x> <y>
Panel layout of the reference (sr.panel): 400 px crops, 6 px gaps: today at x 0, unmatched at 406, matched at 812.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

SCR = pathlib.Path('C:/strehl-scratch/impl/relief')
WT = pathlib.Path('C:/strehl-scratch/impl/wt/relief')
tag, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
names = {'harl': 'harl', 'scarab': 'scarab'}
ref = np.asarray(Image.open(WT / 'experiments/frontier-impl-2026-12-10/screen-rest/pictures' /
                            f'd4-{names[tag]}-full-x{x}-y{y}-s400-today-vs-specstage-relief0.6-unmatched-vs-matched.png').convert('RGB'))
r_today, r_matched = ref[:400, :400].astype(np.int16), ref[:400, 812:1212].astype(np.int16)
MD = SCR / (sys.argv[4] if len(sys.argv) > 4 else 'm')
rep = json.loads((MD / tag / 'report-0.00.json').read_text())
W, H = rep['size_full']


def crop(s):
    a = np.memmap(MD / tag / f'sdr-full-{s}.u16', np.uint16, 'r', shape=(H, W, 3))[y:y + 400, x:x + 400]
    return ((a.astype(np.uint32) + 128) // 257).astype(np.int16)


def light8(a):
    v = a.astype(np.float64) / 255
    v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return v @ np.array([0.2126, 0.7152, 0.0722])


t, r = crop('0.00'), crop('1.00')
lt, lr, lm = light8(t), light8(r), light8(r_matched)
m = lt > 1e-3


def stops(a):
    return [float(np.percentile(np.log2(np.maximum(a[m], 1e-6) / np.maximum(lt[m], 1e-6)), q)) for q in (5, 50, 95)]


d = np.abs(r - r_matched).max(-1)
res = {'tag': tag, 'x': x, 'y': y,
       'today_vs_reference_today_max_codes': int(np.abs(t - r_today).max()),
       'build_vs_reference_matched_codes_mean_p95_max': [float(d.mean()), float(np.percentile(d, 95)), int(d.max())],
       'build_change_stops_p5_p50_p95': stops(lr), 'reference_change_stops_p5_p50_p95': stops(lm),
       'crop_subject_mean_light_today_build_reference': [float(lt[m].mean()), float(lr[m].mean()), float(lm[m].mean())]}
print(json.dumps(res, indent=1))
(SCR / 'results' / f'refcmp-{tag}-{MD.name}.json').write_text(json.dumps(res, indent=1))
