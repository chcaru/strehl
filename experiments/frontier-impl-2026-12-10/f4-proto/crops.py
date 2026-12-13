"""Lane f4-proto: registered crop stacks for many boxes in one pass over a capture's base groups.

  python -X faulthandler crops.py <tag> <capture> <boxes.json> [workers=6] [first=1] [last=9999]

boxes.json: [{"name": ..., "x": ..., "y": ..., "size": ...}, ...] in master pixels.

The method is the census lane's (experiments/frontier-2026-12-10/census/frames.py, VERIFIED there to place
in-focus content within about 0.15 px rms of the master): each plane's last complete base four-shot group is
restored from its .straw into this lane's scratch (the capture is only read), decoded with rawpy
(raw_image_visible copied inside the context, active area, black removed), assembled to camera RGB at every
photosite with the A7CR's fixed sequence (nominal assembly), and resampled onto the master's pixel lattice
through the render's own warp map and coverage scale with a cubic B-spline. Differences from frames.py: one
decode per group serves every box; the warp map and log are this lane's render's.

Not the engine's path: no sub-photosite member compensation, no lateral colour correction, no highlight
fusion, no restoration. Planes are therefore softer than the master; the prototype states where that matters.

Writes C:/strehl-scratch/impl/f4-proto/stacks/<tag>-<name>.npz: planes (1-based plane numbers), rgb (n, s, s, 3)
camera RGB DN, clip (n, s, s), master (s, s, 3) linear, result (s, s, 3) the photograph's sRGB, depth (s, s)
(the depth map's focus page, bilinear, 0-based frame index), box.
"""
import concurrent.futures as cf
import json
import os
import pathlib
import re
import struct
import subprocess
import sys
import time

import numpy as np
import rawpy
import tifffile
from scipy import ndimage as ndi

ROOT = pathlib.Path('C:/strehl-scratch/impl/f4-proto')
ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]   # (sy, sx) per member, as frames.py
HERE = pathlib.Path(__file__).resolve().parent
AUDIT = HERE.parents[1] / 'audit-2026-12-08' / 'capture'


def base_groups(stack):
    os.environ.setdefault('AUDIT_SCRATCH', str(ROOT / 'audit-tmp'))
    sys.path.insert(0, str(AUDIT))
    import common  # noqa: E402 - the audit's journal reader
    out = {}
    for g in common.groups(stack):
        if g['tier'] == 'base' and g['members'] == 4 and g['plane'] is not None:
            out[g['plane']] = g
    return out


def read_map(out_dir):
    maps = sorted(pathlib.Path(out_dir).glob('cache-*warpmap*.txt'))
    chosen = None
    for p in maps:
        if 'S4-infocus' in p.read_text()[:2000]:
            chosen = p
    chosen = chosen or maps[0]
    res, meta = {}, {'path': str(chosen)}
    for line in chosen.read_text().splitlines():
        if line.startswith('plane '):
            w, h = line.split()[1].split('x')
            meta['plane'] = (int(w), int(h))
        m = re.match(r'^(\d+) placed ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16})', line)
        if m:
            v = [struct.unpack('>d', bytes.fromhex(m.group(i)))[0] for i in range(2, 6)]
            res[int(m.group(1))] = (complex(v[0], v[1]), complex(v[2], v[3]))
    return res, meta


def coverage(log):
    m = re.findall(r'field of view scaled to ([0-9.]+)', pathlib.Path(log).read_text(errors='replace'))
    return float(m[-1]) if m else 1.0


def decode(stack, name, tmp):
    tmp.mkdir(parents=True, exist_ok=True)
    src = pathlib.Path(stack) / (name + '.straw')
    if src.exists():
        subprocess.run([str(ARCHIVE), 'restore', str(src), '--output-dir', str(tmp)], check=True, capture_output=True)
        path, temp = tmp / name, True
    else:
        path, temp = pathlib.Path(stack) / name, False
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            sizes = raw.sizes
    finally:
        if temp:
            path.unlink()
    t, l, h, w = sizes.crop_top_margin, sizes.crop_left_margin, sizes.crop_height, sizes.crop_width
    img = img[t:t + h, l:l + w]
    colour = np.array([[desc[pat[y, x]] for x in (0, 1)] for y in (0, 1)])
    cfa = img.astype(np.float32)
    for y in (0, 1):
        for x in (0, 1):
            cfa[y::2, x::2] -= black[pat[y, x]]
    return cfa, img >= 16381, colour


def work(args):
    plane, stack, files, mapab, cover, pw, ph, boxes = args
    tmp = ROOT / 'tmp' / ('p%d' % plane)
    dec = [decode(stack, f, tmp) for f in files]
    H, W = dec[0][0].shape
    a, b = mapab
    res = {}
    for bx in boxes:
        x, y, s = bx['x'], bx['y'], bx['size']
        X, Y = np.meshgrid(np.arange(x, x + s, dtype=np.float64), np.arange(y, y + s, dtype=np.float64))
        px = cover * ((X + 0.5) / 2.0 - pw / 2.0)
        py = cover * ((Y + 0.5) / 2.0 - ph / 2.0)
        z = a * (px + 1j * py) + b
        sx, sy = 2.0 * (z.real + pw / 2.0) - 0.5, 2.0 * (z.imag + ph / 2.0) - 0.5
        x0, y0 = int(np.floor(sx.min())) - 8, int(np.floor(sy.min())) - 8
        x1, y1 = int(np.ceil(sx.max())) + 9, int(np.ceil(sy.max())) + 9
        hh, ww = y1 - y0, x1 - x0
        rgb = np.zeros((hh, ww, 3), np.float32)
        cnt = np.zeros((hh, ww, 3), np.float32)
        clip = np.zeros((hh, ww), bool)
        yy = np.arange(y0, y1)[:, None]
        xx = np.arange(x0, x1)[None, :]
        for (cfa, cl, colour), (dy, dx) in zip(dec, SEQ):
            qy, qx = yy - dy, xx - dx
            ok = (qy >= 0) & (qy < H) & (qx >= 0) & (qx < W)
            qyc, qxc = np.clip(qy, 0, H - 1), np.clip(qx, 0, W - 1)
            v = cfa[qyc, qxc]
            clip |= cl[qyc, qxc] & ok
            col = colour[qyc % 2, qxc % 2]
            for i, c in enumerate('RGB'):
                sel = (col == c) & ok
                rgb[..., i][sel] += v[sel]
                cnt[..., i][sel] += 1
        rgb /= np.maximum(cnt, 1)
        out = np.empty((s, s, 3), np.float32)
        for c in range(3):
            out[..., c] = ndi.map_coordinates(rgb[..., c], [sy - y0, sx - x0], order=3, mode='nearest')
        cl = ndi.map_coordinates(clip.astype(np.float32), [sy - y0, sx - x0], order=1, mode='nearest') > 0.05
        res[bx['name']] = (out, cl)
    try:
        tmp.rmdir()
    except OSError:
        pass
    return plane, res


def main():
    tag, stack, boxes_path = sys.argv[1], sys.argv[2], sys.argv[3]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    first = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    last = int(sys.argv[6]) if len(sys.argv) > 6 else 9999
    boxes = json.loads(pathlib.Path(boxes_path).read_text())
    od = ROOT / 'out' / tag
    maps, meta = read_map(od)
    cover = coverage(od / 'log.txt')
    pw, ph = meta['plane']
    groups = base_groups(stack)
    planes = [p for p in sorted(groups) if (p - 1) in maps and first <= p <= last]
    print('map', meta['path'], 'cover', cover, 'planes', len(planes), planes[0], planes[-1], flush=True)
    jobs = [(p, stack, groups[p]['files'], maps[p - 1], cover, pw, ph, boxes) for p in planes]
    stacks = {bx['name']: {} for bx in boxes}
    t0 = time.time()
    with cf.ProcessPoolExecutor(workers) as ex:
        for plane, res in ex.map(work, jobs):
            for k, v in res.items():
                stacks[k][plane] = v
            print('plane', plane, '%.0f s' % (time.time() - t0), flush=True)
    master = tifffile.memmap(str(od / 'master.tiff'), mode='r')
    result = tifffile.imread(str(od / 'result.tiff'))
    d = tifffile.imread(str(od / 'result.depth.tif'))
    sd = ROOT / 'stacks'
    sd.mkdir(parents=True, exist_ok=True)
    cell = master.shape[1] / d.shape[-1]
    for bx in boxes:
        x, y, s = bx['x'], bx['y'], bx['size']
        pl = sorted(stacks[bx['name']])
        rgb = np.stack([stacks[bx['name']][p][0] for p in pl])
        clip = np.stack([stacks[bx['name']][p][1] for p in pl])
        yy, xx = np.meshgrid((np.arange(y, y + s) + 0.5) / cell - 0.5, (np.arange(x, x + s) + 0.5) / cell - 0.5, indexing='ij')
        depth = ndi.map_coordinates(d[0], [yy, xx], order=1, mode='nearest').astype(np.float32)
        np.savez(sd / ('%s-%s.npz' % (tag, bx['name'])), planes=np.array(pl), rgb=rgb, clip=clip,
                 master=np.asarray(master[y:y + s, x:x + s, :3], np.float32),
                 result=np.asarray(result[y:y + s, x:x + s, :3]), depth=depth, box=np.array([x, y, s]))
        print('saved', bx['name'], rgb.shape, flush=True)


if __name__ == '__main__':
    main()
