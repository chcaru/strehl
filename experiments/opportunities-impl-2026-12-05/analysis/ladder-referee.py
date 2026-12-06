"""Which highlight companion agrees with the base exposure where the base exposure is valid?

  python ladder-referee.py <base-only/master.tiff> <arm/master.tiff> [<arm/master.tiff> ...]

The base-only master is the same capture rendered with STREHL_HIGHLIGHT_FUSION=off. Its pins are read
per colour as that colour's maximum (white balance gives each colour its own). Sites whose every
colour in the base-only master is under 0.70 of its own pin are valid base measurements; among them, the sites an arm changed (|arm - base| over 1 % of
the base value in some colour) are the fusion's guard and ramp neighbourhoods. There the arm should
reproduce the base up to noise: per arm and colour, the median and the 10th/90th percentiles of
arm / base, by base level (fractions of the pin).
"""
import sys

import numpy as np
import tifffile


def main():
    base = np.asarray(tifffile.memmap(sys.argv[1]), dtype=np.float32)
    pins = base.reshape(-1, 3).max(0)
    print('base-only pins (per-colour max) R %.4f G %.4f B %.4f' % tuple(pins))
    frac = (base / pins).max(2)                      # the site's nearest colour to its pin
    valid = frac < 0.70
    pin = 1.0
    for path in sys.argv[2:]:
        arm = np.asarray(tifffile.memmap(path), dtype=np.float32)
        changed = valid & (np.abs(arm - base) > 0.01 * np.maximum(base, 1e-4)).any(2)
        print('== %s: %d valid base sites changed by the fusion (%.3f %% of the frame)'
              % (path, int(changed.sum()), 100 * float(changed.mean())))
        lvl = frac
        for lo, hi in ((0.02, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 0.7)):
            sel = changed & (lvl >= lo * pin) & (lvl < hi * pin)
            if sel.sum() < 100:
                continue
            parts = []
            for c, name in enumerate('RGB'):
                r = arm[..., c][sel] / np.maximum(base[..., c][sel], 1e-5)
                p10, p50, p90 = np.percentile(r, [10, 50, 90])
                parts.append('%s %.3f [%.3f, %.3f]' % (name, p50, p10, p90))
            print('  base %.2f-%.2f of pin, %8d sites: arm/base %s' % (lo, hi, int(sel.sum()), '  '.join(parts)))


main()
