"""Score one arm's renders against the default with the second-subject harness.

  python score.py STACK DEFAULT_DIR ARM_DIR NAME=VALUE [--cli PATH]

DEFAULT_DIR holds `gpu-default{,-odd,-even}{.tiff,-master.tiff}` (render-one.py
labels); ARM_DIR the arm's `gpu-switch{...}`. Links the default's files into ARM_DIR
(hard links, same volume), runs `scripts/second-subject.py --reuse --keep --fold gpu`
there, then adds:

- plain-ground noise on the full linear masters: the darkest fifth of 256 px tiles by
  the default's mean; per tile the standard deviation of green after removing a 9 px
  box mean (high-pass), and of `(odd - even) / 2` (the like quantity); median over
  tiles of switch / default. What fools the high-pass read: smoothing lowers it as
  averaging does, and residual structure on the ground raises both arms alike;
- the arm's log: planes assembled from measured positions (passed / refused / other),
  planes demoted to member 1 by the gate, groups not placed, and the variance scales.

Writes ARM_DIR/score.json.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

import numpy as np
import tifffile
from scipy.ndimage import uniform_filter

T = 256
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]


def green(p):
    return np.ascontiguousarray(tifffile.imread(p)[..., 1], dtype=np.float32)


def ground_noise(d, s):
    dm, sm = green(d / 'gpu-default-master.tiff'), green(s / 'gpu-switch-master.tiff')
    h, w = dm.shape
    tiles = [(y, x) for y in range(0, h - T + 1, T) for x in range(0, w - T + 1, T)]
    mean = np.array([dm[y:y + T, x:x + T].mean() for y, x in tiles])
    ground = [t for t, m in zip(tiles, mean) if m <= np.percentile(mean, 20)]

    def hp(a, y, x):
        t = a[y:y + T, x:x + T]
        return float((t - uniform_filter(t, 9))[8:-8, 8:-8].std())

    full = [hp(sm, y, x) / hp(dm, y, x) for y, x in ground]
    del dm, sm
    half = []
    od, ev = green(d / 'gpu-default-odd-master.tiff'), green(d / 'gpu-default-even-master.tiff')
    dd = (od - ev) / 2
    del od, ev
    os_, es = green(s / 'gpu-switch-odd-master.tiff'), green(s / 'gpu-switch-even-master.tiff')
    ds = (os_ - es) / 2
    del os_, es
    for y, x in ground:
        half.append(float(ds[y:y + T, x:x + T].std() / dd[y:y + T, x:x + T].std()))
    return {'ground_tiles': len(ground), 'highpass_sd_switch_over_default': float(np.median(full)),
            'half_difference_sd_switch_over_default': float(np.median(half))}


def counts(log):
    text = open(log, encoding='utf-8', errors='replace').read()
    lines = text.splitlines()
    n11 = [l for l in lines if 'assembled from measured positions' in l and 'frame' in l and 'NOT' not in l]
    out = {
        'n11_assembled': len(n11),
        'n11_passed_gate': sum('passed the gate' in l for l in n11),
        'n11_refused_by_gate': sum('refused by the gate' in l for l in n11),
        'n11_incomplete_or_other': sum('incomplete' in l or 'more than four' in l for l in n11),
        'n11_not_placed': sum('NOT assembled from measured' in l for l in lines),
        'gate_demoted_lines': len({m.group(1) for l in lines for m in [re.search(r'frame (\d+) demoted to member 1', l)] if m}),
        'folded_demoted_lines': sum('its members folded as single-shot light' in l for l in lines),
    }
    scales = [float(m.group(1)) for l in n11 for m in [re.search(r'\(([0-9.]+) x an assembled plane\)', l)] if m]
    weights = [float(x) for l in n11 for x in re.findall(r' w ([0-9.]+)', l)]
    fields = [float(x) for l in n11 for x in re.findall(r' field ([0-9.]+)', l)]
    if scales:
        out['variance_scale_median_min_max'] = [float(np.median(scales)), min(scales), max(scales)]
    if weights:
        out['member_weight_median_p10_min'] = [float(np.median(weights)), float(np.percentile(weights, 10)), min(weights)]
    if fields:
        out['field_px_median_p90_max'] = [float(np.median(fields)), float(np.percentile(fields, 90)), max(fields)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('default', type=pathlib.Path)
    ap.add_argument('arm', type=pathlib.Path)
    ap.add_argument('switch')
    ap.add_argument('--cli', default=r'C:\strehl-scratch\n11-out\bin\strehl-n11.exe')
    a = ap.parse_args()
    for part in ('', '-odd', '-even'):
        for suffix in ('.tiff', '-master.tiff'):
            src = a.default / f'gpu-default{part}{suffix}'
            dst = a.arm / f'gpu-default{part}{suffix}'
            if not dst.exists():
                os.link(src, dst)
    harness = REPO / 'scripts' / 'second-subject.py'
    p = subprocess.run([sys.executable, str(harness), a.stack, '--switch', a.switch, '--out', str(a.arm),
                        '--fold', 'gpu', '--cli', a.cli, '--reuse', '--keep'],
                       capture_output=True, text=True)
    (a.arm / 'harness.out').write_text(p.stdout + p.stderr)
    report = {'stack': a.stack, 'switch': a.switch, 'harness_exit': p.returncode,
              'ground': ground_noise(a.default, a.arm), 'log': counts(a.arm / 'gpu-switch.log'),
              'default_log': counts(a.default / 'gpu-default.log')}
    (a.arm / 'score.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
