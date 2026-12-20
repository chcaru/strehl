"""Review of qf-clidevelop Part 2A: does the violet count move with the threshold, and is the heal's
brightening the heal tool's or the source's?

    python -I violet-sweep.py <today HDR.avif> <healed HDR.avif> <out.json>

Reads the lane's two full-size HDR exports (read-only). Window: the lane's own (centre (4318, 4682),
half-width 15 px at native size). Violet test as the lane's vnum.py, with its two constants swept:
green under `ratio` of min(red, blue), and min(red, blue) above `floor` nits. Also, in the TODAY file:
the mean BT.2020 luminance of the oval at the heal's source (20 px straight up, arm d) against the
healed oval, to say whether the healed oval's light is the copied source's light.
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / 'qf-clidevelop' / 'scripts'))
from pairs_lib import LUMA_2020, nits  # noqa: E402

today_p, healed_p, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
X0, Y0, S = 4200, 4560, 240


def crop(p):
    a = imagecodecs.avif_decode(pathlib.Path(p).read_bytes())
    return nits(a[Y0:Y0 + S, X0:X0 + S, :3])


a, b = crop(today_p), crop(healed_p)
yy, xx = np.mgrid[Y0:Y0 + S, X0:X0 + S] + 0.5
near = (np.abs(xx - 0.5 - 4318) < 15) & (np.abs(yy - 0.5 - 4682) < 15)
res = {'window': 'x 4304..4332, y 4668..4696 (the lane\'s vnum.py window)', 'sweep': []}
for ratio in (0.6, 0.7, 0.8, 0.9, 0.95):
    for floor in (0.5, 1.0, 2.0, 5.0, 10.0):
        row = {'ratio': ratio, 'floor_nits': floor}
        for n, x in (('today', a), ('healed', b)):
            r, g, bl = x[..., 0], x[..., 1], x[..., 2]
            v = (g < ratio * np.minimum(r, bl)) & (np.minimum(r, bl) > floor)
            row[n] = int((v & near).sum())
        res['sweep'].append(row)


def oval(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


la, lb = a @ LUMA_2020, b @ LUMA_2020
dst = oval(4319.5, 4683.5, 8, 9)
src = oval(4319.5, 4683.5 - 20, 8, 9)
ring_dst = oval(4319.5, 4683.5, 11, 12) & ~dst
ring_src = oval(4319.5, 4663.5, 11, 12) & ~src
res['heal'] = {
    'today_dst_oval_mean': round(float(la[dst].mean()), 1),
    'healed_dst_oval_mean': round(float(lb[dst].mean()), 1),
    'today_src_oval_mean': round(float(la[src].mean()), 1),
    'today_dst_ring_mean': round(float(la[ring_dst].mean()), 1),
    'today_src_ring_mean': round(float(la[ring_src].mean()), 1),
    'healed_minus_source_per_pixel_p50': round(float(np.median(lb[dst] - la[src])), 1),
    'healed_minus_source_per_pixel_abs_p90': round(float(np.percentile(np.abs(lb[dst] - la[src]), 90)), 1),
}
# Column profile: the bright edge's luminance by row through the place, today, to see the gradient.
res['row_profile_today_x4315_4324'] = [round(float(la[y - Y0, 4315 - X0:4325 - X0].mean()), 1)
                                       for y in range(4650, 4705, 3)]
out.write_text(json.dumps(res, indent=1), encoding='utf-8')
print(json.dumps(res, indent=1))
