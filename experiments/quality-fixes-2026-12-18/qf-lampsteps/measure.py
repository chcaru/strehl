"""qf-lampsteps, question 1: per-frame block sums per CFA site, read-only, for the light-step estimator.

    python measure.py CAPTURE_DIR OUT.npz [--workers 3] [--plant GAIN] [--limit N] [--frames a,b,...]

For every RAW archive bound in the capture's events.jsonl (plane, tier, group_id, member_index,
shutter), the archive is restored by this lane's own build of strehl-raw-archive into a temporary
folder in the lane's scratch, decoded with rawpy (raw_image_visible copied inside the context), and
the temporary file is deleted. Nothing is written into the capture.

Per frame it keeps, on a grid of 128 x 128 photosite blocks inside the decoded active area (rawpy's
raw_image_visible cut to LibRaw's crop rectangle, which equals the engine's active area; never padding)
less a 64 photosite margin:
- sums[by, bx, site]: the sum over black of each CFA site (site = 2 * (y % 2) + x % 2 of the
  visible image), 64 x 64 samples per site per block;
- sx2 / sy2: the same block sums with the window moved by 2 photosites in x / in y (the same CFA
  site, the scene moved: the shift control, true gain 1);
- clip[by, bx]: photosites at or above 0.95 of the range over black (near the clip, where the
  sensor is not linear);
- with --plant G, a second set from the same frame with its light over black multiplied by G, pinned at
  16383 (the planted-gain control, true gain G).
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool

import numpy as np
import rawpy

ARCHIVE = 'C:/strehl-scratch/impl/wt/qf-lampsteps/target/release/strehl-raw-archive.exe'
TMP_ROOT = 'C:/strehl-scratch/impl/qf-lampsteps/tmp'
B, MARGIN = 128, 64
# The engine's usable white for the A7CR (decode-check.rs printed `levels black=512 white=15360`);
# LibRaw reports 16383. The active area is LibRaw's crop rectangle: on the check frame, its per-site sums
# over the whole area and a 512 px block equal the engine's exactly (VERIFIED, qf-lampsteps.md).
ENGINE_WHITE = 15360.0


def binding(cap):
    rows = {}
    for line in open(cap / 'events.jsonl'):
        e = json.loads(line)
        if e.get('event') not in ('capture_buffered', 'capture_complete'):
            continue
        d = e['data']
        exp = d.get('exposure') or {}
        for f in (d.get('response') or {}).get('files') or []:
            name = f['name'] + '.straw'
            rows[name] = {'name': name, 'plane': f.get('plane', d.get('ordinal')),
                          'ordinal': d.get('ordinal'), 'tier': f.get('tier') or d.get('tier') or 'base',
                          'group': f.get('group_id'), 'member': f.get('member_index'),
                          'shutter': exp.get('shutter'), 'iso': exp.get('iso'), 'unix_ms': e.get('unix_ms')}
    return [rows[k] for k in sorted(rows)]


def grid_sums(cfa, oy, ox, nby, nbx):
    win = cfa[MARGIN + oy:MARGIN + oy + nby * B, MARGIN + ox:MARGIN + ox + nbx * B]
    s = win.reshape(nby, B // 2, 2, nbx, B // 2, 2).sum(axis=(1, 4), dtype=np.float64)
    return s.transpose(0, 2, 1, 3).reshape(nby, nbx, 4).astype(np.float32)


def summarise(img, black, pattern, white, plant=None):
    h, w = img.shape
    nby, nbx = (h - 2 * MARGIN - 2) // B, (w - 2 * MARGIN - 2) // B
    if plant is not None:
        # The gain is planted on the light (over black), as a change of light would act; black stays.
        bl0 = np.empty(img.shape, np.float64)
        for y in (0, 1):
            for x in (0, 1):
                bl0[y::2, x::2] = black[pattern[y, x]]
        img = np.clip(np.rint((img - bl0) * plant + bl0), 0, 16383).astype(np.uint16)
        del bl0
    cfa = img.astype(np.float32)
    bl = np.empty((2, 2), np.float32)
    for y in (0, 1):
        for x in (0, 1):
            bl[y, x] = black[pattern[y, x]]
            cfa[y::2, x::2] -= bl[y, x]
    top = 0.95 * (white - float(bl.max()))
    near = cfa[MARGIN:MARGIN + nby * B, MARGIN:MARGIN + nbx * B] >= top
    clip = near.reshape(nby, B, nbx, B).sum(axis=(1, 3)).astype(np.int32)
    return {'sums': grid_sums(cfa, 0, 0, nby, nbx), 'sx2': grid_sums(cfa, 0, 2, nby, nbx),
            'sy2': grid_sums(cfa, 2, 0, nby, nbx), 'clip': clip}


def decode(straw):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='m-', dir=TMP_ROOT))
    try:
        if straw.name.endswith('.straw'):
            subprocess.run([ARCHIVE, 'restore', str(straw), '--output-dir', str(tmp)], check=True,
                           capture_output=True)
            arw = tmp / straw.name[:-len('.straw')]
        else:
            arw = straw
        with rawpy.imread(str(arw)) as raw:
            z = raw.sizes
            img = raw.raw_image_visible[z.crop_top_margin:z.crop_top_margin + z.crop_height,
                                        z.crop_left_margin:z.crop_left_margin + z.crop_width].copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pattern = raw.raw_pattern.copy()
        return img, black, pattern, ENGINE_WHITE
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def work(args):
    path, plant = args
    img, black, pattern, white = decode(pathlib.Path(path))
    out = summarise(img, black, pattern, white)
    if plant:
        p = summarise(img, black, pattern, white, plant)
        out.update({'p_sums': p['sums'], 'p_clip': p['clip']})
    out['meta'] = {'shape': list(img.shape), 'black': black.tolist(), 'pattern': pattern.tolist(),
                   'white': white, 'max': int(img.max())}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('capture')
    ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--plant', type=float, default=None)
    ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--frames', default=None)
    a = ap.parse_args()
    cap = pathlib.Path(a.capture)
    pathlib.Path(TMP_ROOT).mkdir(parents=True, exist_ok=True)
    rows = binding(cap)
    present = {p.name for p in cap.glob('frame-*.straw')} | {p.name for p in cap.glob('frame-*.ARW')}
    rows = [r for r in rows if r['name'] in present]
    if a.frames:
        keep = set(a.frames.split(','))
        rows = [r for r in rows if r['name'] in keep]
    if a.limit:
        rows = rows[:a.limit]
    t0 = time.time()
    res = []
    with Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap(work, [(str(cap / x['name']), a.plant) for x in rows])):
            res.append(r)
            if i % 20 == 0 or i == len(rows) - 1:
                print(f'{i + 1}/{len(rows)} {rows[i]["name"]} {time.time() - t0:.0f} s', flush=True)
    arrays = {k: np.stack([r[k] for r in res]) for k in res[0] if k != 'meta'}
    meta = {'capture': str(cap), 'rows': rows, 'frames': [r['meta'] for r in res], 'block': B,
            'margin': MARGIN, 'plant': a.plant}
    np.savez_compressed(a.out, meta=np.array(json.dumps(meta)), **arrays)
    print('wrote', a.out, {k: v.shape for k, v in arrays.items()})


if __name__ == '__main__':
    sys.exit(main())
