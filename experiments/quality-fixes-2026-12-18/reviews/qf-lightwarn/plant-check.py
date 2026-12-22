"""Review of qf-lightwarn: the measure written again from its description, on rawpy's decode, and plants the lane left out.

    python -I plant-check.py <strehl-raw-archive.exe> <tmp dir> <capture> <plane a> <plane b> [<plane c far away>]

Member 1 of the group the capture's events name last at each plane is restored into <tmp dir>, decoded with rawpy
(copied inside the context), and cut to the crop LibRaw reports. The step a -> b is computed by a second
implementation of the lane's rule (128 px blocks, 64 px margin, sums over black, blocks with a photosite at or over
95 % of the range 512 to 15 360 left out, 300 DN, the median log ratio). Then plane b's photosites are changed:
each plant scales the light over black and clips at 16 383, before the blocks are made. Nothing is written into the
capture.
"""
import json
import math
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

BLACK, WHITE, CLIP = 512, 15360, 16383


def frame(archive, tmp, cap, plane):
    name = None
    for line in open(cap / 'events.jsonl', encoding='utf-8'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get('event') in ('capture_buffered', 'capture_complete'):
            for f in (e['data'].get('response') or {}).get('files') or []:
                tier = f.get('tier') or e['data'].get('tier') or 'base'
                if f.get('plane') == plane and f.get('member_index', 1) == 1 and tier == 'base':
                    name = f['name']
    d = tempfile.mkdtemp(prefix='c-', dir=tmp)
    try:
        subprocess.run([archive, 'restore', str(cap / (name + '.straw')), '--output-dir', d], check=True,
                       capture_output=True)
        with rawpy.imread(str(pathlib.Path(d) / name)) as raw:
            s, full = raw.sizes, raw.raw_image.copy()
            col = raw.raw_colors[s.crop_top_margin:s.crop_top_margin + 2, s.crop_left_margin:s.crop_left_margin + 2]
            col = col.copy()
        v = full[s.crop_top_margin:s.crop_top_margin + s.crop_height,
                 s.crop_left_margin:s.crop_left_margin + s.crop_width]
        return v.copy(), col
    finally:
        shutil.rmtree(d, ignore_errors=True)


def blocks(v):
    h, w = v.shape
    r, c = (h - 128) // 128, (w - 128) // 128
    q = v[64:64 + r * 128, 64:64 + c * 128]
    top = q.reshape(r, 128, c, 128).max(axis=(1, 3))
    s = [(q[k // 2::2, k % 2::2].astype(np.float64) - BLACK).reshape(r, 64, c, 64).sum(axis=(1, 3)) for k in range(4)]
    return np.stack(s, -1).reshape(-1, 4), (top >= math.ceil(BLACK + 0.95 * (WHITE - BLACK))).ravel()


def step(a, b):
    ok = ~(a[1] | b[1])
    x, y = a[0][ok], b[0][ok]
    q = (x >= 300 * 4096) & (y >= 300 * 4096)
    if q.sum() < 8:
        return None, int(q.sum()), int(ok.sum()), []
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.log(y / x)
    return (float(np.median(r[q])), int(q.sum()), int(ok.sum()),
            [float(np.median(r[q[:, s], s])) if q[:, s].sum() >= 8 else float('nan') for s in range(4)])


def say(name, s):
    j, pairs, blocks_ok, sites = s
    if j is None:
        print('  %-66s no reading (%d pairs, %d blocks clear of the clip)' % (name, pairs, blocks_ok))
        return
    print('  %-66s %+7.2f %%  %s  colours %s  pairs %d, blocks clear %d' % (
        name, 100 * math.expm1(j), 'STEP WARNS' if abs(math.expm1(j)) >= 0.04 else 'silent    ',
        ' '.join('%+.1f' % (100 * math.expm1(x)) for x in sites), pairs, blocks_ok))


def main():
    archive, tmp, cap = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    pathlib.Path(tmp).mkdir(parents=True, exist_ok=True)
    (a, col), (b, _) = (frame(archive, tmp, cap, int(p)) for p in sys.argv[4:6])
    A = blocks(a)
    print('%s planes %s and %s, size %s' % (cap.name, sys.argv[4], sys.argv[5], a.shape))
    h, w = b.shape
    colour = np.tile(col, (h // 2, w // 2))
    x = np.broadcast_to(np.linspace(0, 1, w), (h, w))

    def plant(gain, src=b):
        g = np.where(src > BLACK, np.rint((src.astype(np.float64) - BLACK) * gain + BLACK), src)
        return blocks(np.clip(g, 0, CLIP).astype(np.uint16))
    say('nothing planted', step(A, blocks(b)))
    say('every colour x 0.90', step(A, plant(0.9)))
    say('every colour x 1.10 (clips more)', step(A, plant(1.1)))
    say('every colour x 1.50 (clips much more)', step(A, plant(1.5)))
    say('red only x 0.85', step(A, plant(np.where(colour == 0, 0.85, 1.0))))
    say('blue only x 0.85', step(A, plant(np.where(colour == 2, 0.85, 1.0))))
    say('red x 0.90 and blue x 1.10', step(A, plant(np.where(colour == 0, 0.9, np.where(colour == 2, 1.1, 1.0)))))
    lit = (A[0][:, 1] >= 300 * 4096) & ~A[1]
    cols = (w - 128) // 128
    cx = np.arange(len(lit)) % cols
    edge = np.quantile(cx[lit], 0.45)
    part = np.broadcast_to(np.arange(w) < 64 + (edge) * 128, (h, w))
    say('one of two lamps: the left 45 % of the lit blocks x 0.70', step(A, plant(np.where(part, 0.7, 1.0))))
    say('one of two lamps fades across the frame: x 0.70 left to x 1 right', step(A, plant(0.7 + 0.3 * x)))
    if len(sys.argv) > 6:
        c, _ = frame(archive, tmp, cap, int(sys.argv[6]))
        say('a focus jump (plane %s instead), nothing planted' % sys.argv[6], step(A, blocks(c)))
        say('the same focus jump and x 0.90', step(A, plant(0.9, c)))
        say('the same focus jump and x 0.95', step(A, plant(0.95, c)))


if __name__ == '__main__':
    main()
