"""Reduces single frames (or the first shot of each base group) to small cell pictures. Reads captures only.

    python -B cells.py OUT.npz FOLDER [--tier base] [--workers 4]

A cell is 16 x 16 sensor px. For each frame: the mean of green, red and blue over black (DN), and the fine detail of
green over its expected noise (the measure of qf-sternocera's find-focus.py: |blur 0.7 - blur 2.5| over the injected
model's noise, here averaged over the cell). Also a stand-in for the camera's live view: green at 1024 px width in 8 bits
through a JPEG, exposed so that its 99.5th percentile is white. Times are kept a frame, decode and reduction apart.
"""
import argparse
import io
import json
import os
import pathlib
import subprocess
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rawpy
from PIL import Image
from scipy.ndimage import gaussian_filter

ARCHIVE = 'C:/strehl-scratch/impl/qf-sternocera/bin/strehl-raw-archive.exe'
SCRATCH = 'G:/strehl-work/tb2-director/tmp'
GAIN, READ = 0.404, 1.334
CELL = 16


def frames(folder, tier='base'):
    """[(focus, seconds, file)], the first file of each exposure, in the order taken."""
    foci = json.loads((pathlib.Path(folder) / 'manifest.json').read_text())['focus_positions']
    out, seen = [], set()
    for line in (pathlib.Path(folder) / 'events.jsonl').read_text(encoding='utf-8').splitlines():
        e = json.loads(line) if line.strip() else {}
        if e.get('event') != 'capture_buffered':
            continue
        d = e['data']
        if (d.get('tier') or 'base') != tier and tier != 'all':
            continue
        c = d['exposure']['shutter']
        key = (d['ordinal'], c)
        if key in seen:
            continue
        seen.add(key)
        out.append((foci[d['ordinal']], (c >> 16) / (c & 0xffff),
                    str(pathlib.Path(folder) / (d['response']['files'][0]['name'] + '.straw'))))
    return out


def cell_mean(a, n):
    h, w = a.shape[0] // n, a.shape[1] // n
    return a[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3))


def one(job):
    at, s, path = job
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(dir=SCRATCH) as t:
        subprocess.run([ARCHIVE, 'restore', path, '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(next(pathlib.Path(t).iterdir()))) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, np.float32)
            pat = raw.raw_pattern.copy()
    t1 = time.perf_counter()
    plane = {}
    for y in (0, 1):
        for x in (0, 1):
            plane.setdefault(int(pat[y, x]), []).append(img[y::2, x::2].astype(np.float32) - black[pat[y, x]])
    g = (plane[1][0] + plane[3][0]) / 2
    n = CELL // 2
    var = READ ** 2 / 2 + GAIN * np.maximum(gaussian_filter(g, 8), 0) / 2
    d = np.abs(gaussian_filter(g, .7) - gaussian_filter(g, 2.5)) / np.sqrt(var)
    res = [cell_mean(g, n), cell_mean(plane[0][0], n), cell_mean(plane[2][0], n), cell_mean(d, n)]
    # the live view's stand-in
    small = np.asarray(Image.fromarray(g).resize((1024, round(1024 * g.shape[0] / g.shape[1])), Image.BOX))
    v = np.clip(small / max(np.percentile(small, 99.5), 1), 0, 1) ** (1 / 2.2)
    b = io.BytesIO()
    Image.fromarray((v * 255 + .5).astype(np.uint8)).save(b, 'JPEG', quality=80)
    live = np.asarray(Image.open(io.BytesIO(b.getvalue())))
    return at, s, path, np.stack(res).astype(np.float32), live, t1 - t0, time.perf_counter() - t1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('folder')
    ap.add_argument('--tier', default='base')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    os.makedirs(SCRATCH, exist_ok=True)
    jobs = frames(a.folder, a.tier)
    t0 = time.perf_counter()
    with ProcessPoolExecutor(a.workers) as ex:
        r = list(ex.map(one, jobs))
    wall = time.perf_counter() - t0
    np.savez_compressed(a.out, focus=[x[0] for x in r], seconds=[x[1] for x in r], path=[x[2] for x in r],
                        cells=np.stack([x[3] for x in r]), live=np.stack([x[4] for x in r]),
                        decode_s=[x[5] for x in r], reduce_s=[x[6] for x in r])
    print(json.dumps({'folder': a.folder, 'frames': len(r), 'wall_s': round(wall, 1), 'workers': a.workers,
                      'decode_s_median': round(float(np.median([x[5] for x in r])), 2),
                      'reduce_s_median': round(float(np.median([x[6] for x in r])), 2)}))


if __name__ == '__main__':
    main()
