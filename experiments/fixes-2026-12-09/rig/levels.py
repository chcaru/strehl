"""Levels of named regions in RAWs of a run (exposure choice): per region the green median, p99 and
p99.9 (DN over black), the share of clipped photosites, and the frame's exposure from EXIF if given.

  python levels.py <capture folder> <regions.json> [--frames N]

regions.json: {"name": [top, left, height, width], ...} in active-area photosites (measure.load's
visible frame; offsets of a few px against the active crop do not matter here).
"""
import argparse
import json

import numpy as np

import measure as M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('regions')
    ap.add_argument('--frames', type=int, default=0)
    a = ap.parse_args()
    reg = json.load(open(a.regions))
    fr = M.frames_of(a.folder)
    if a.frames:
        fr = fr[:a.frames]
    for f in fr:
        d = M.load(a.folder, f[1])
        g, _ = M.greens(d)
        row = {'name': f[1], 'focus': f[0], 'shutter': f[4], 'raw_max': d['raw_max']}
        for n, (t, l, h, w) in reg.items():
            sub = g[:, t // 2:(t + h) // 2, l // 2:(l + w) // 2]
            cl = d['clip'][t:t + h, l:l + w]
            row[n] = {'median': round(float(np.median(sub)), 1), 'p99': round(float(np.percentile(sub, 99)), 1),
                      'p999': round(float(np.percentile(sub, 99.9)), 1), 'clip_share': round(float(cl.mean()), 5)}
        print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
