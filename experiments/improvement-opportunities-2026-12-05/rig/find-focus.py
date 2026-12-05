"""Coarse live-view focus search: where along the lens's travel is the subject sharp?

  python find-focus.py <from> <to> <step> <out folder>

Moves the lens through the positions (always upward, the first approached from below), takes
the host's live-view frame at each and scores it: mean squared 3x3 Laplacian of luminance and
its 99.9th percentile, per 8 x 6 tile. Saves the frames and scores.json.
"""
import io
import json
import pathlib
import sys
import time

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

lo, hi, step = map(int, sys.argv[1:4])
out = pathlib.Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)


def settled(timeout=120):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def focus(t):
    settled()
    bench.cmd('focus', target=t)
    bench.wait(lambda a: not a['busy'] and a.get('position') == t, 90)


def frame():
    stamp = bench.state()['preview'].get('sequence')
    end = time.time() + 6
    while time.time() < end:
        p = bench.state()['preview']
        if p.get('fresh') and p.get('sequence') != stamp:
            break
        time.sleep(0.1)
    r = bench.client.get(bench.URL + '/api/preview', timeout=7)
    r.raise_for_status()
    return r.content


rows = []
focus(max(1509, lo - 128))
for t in range(lo, hi + 1, step):
    focus(t)
    time.sleep(0.4)
    jpg = frame()
    (out / ('lv-%05d.jpg' % t)).write_bytes(jpg)
    a = np.asarray(Image.open(io.BytesIO(jpg)).convert('L'), dtype=np.float32)
    lap = ndimage.laplace(ndimage.gaussian_filter(a, 0.7)) ** 2
    h, w = lap.shape[0] // 6 * 6, lap.shape[1] // 8 * 8
    tiles = lap[:h, :w].reshape(6, h // 6, 8, w // 8).mean(axis=(1, 3))
    rows.append({'position': t, 'energy': float(lap.mean()), 'p999': float(np.percentile(lap, 99.9)),
                 'tiles': tiles.round(2).tolist(), 'mean_level': float(a.mean())})
    print(t, round(rows[-1]['energy'], 2), round(rows[-1]['p999'], 1), round(rows[-1]['mean_level'], 1), flush=True)
(out / 'scores.json').write_text(json.dumps(rows))
