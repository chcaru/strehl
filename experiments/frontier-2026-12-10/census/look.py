"""Census lane: views for looking. Native crops are never resampled; enlargements are nearest-neighbour.

  python look.py overview <tag>                       1400 px wide orientation picture (resized: orientation only)
  python look.py crop <tag> <x> <y> [size=400] [zoom=1] [src=dev|result|master|keyoff] [stretch=1] [name=]
  python look.py pair <tagA>:<src> <tagB>:<src> <x> <y> [size=200] [zoom=2]    two sources side by side, same transform

src: dev = the desktop's default export (key-on.tiff, or dev.tiff when no ground was keyed), result = the engine
photograph (result.tiff), keyoff = default recipe without the ground key, master = the linear master divided by
(white= times) the tone white (from the master's description; else the 99.9th percentile) through the sRGB curve.
stretch multiplies the 8-bit codes (for looking into the ground). Files go to C:/strehl-scratch/frontier/shared/census/.
"""
import json
import pathlib
import re
import sys

import numpy as np
import tifffile
from PIL import Image

SCR = pathlib.Path('C:/strehl-scratch/frontier/census')
SH = pathlib.Path('C:/strehl-scratch/frontier/shared/census')
SH.mkdir(parents=True, exist_ok=True)


def path_of(tag, src):
    out = SCR / 'out' / tag
    if src == 'dev':
        return out / 'key-on.tiff' if (out / 'key-on.tiff').exists() else out / 'dev.tiff'
    return {'result': out / 'result.tiff', 'keyoff': out / 'key-off.tiff', 'master': out / 'master.tiff'}[src]


def cache8(tag, src):
    """8-bit view of a developed source as a memory-mapped .npy (made once)."""
    p = path_of(tag, src)
    c = SCR / 'cache8' / ('%s-%s.npy' % (tag, src))
    c.parent.mkdir(parents=True, exist_ok=True)
    if not c.exists() or c.stat().st_mtime < p.stat().st_mtime:
        a = tifffile.imread(str(p))
        if a.dtype == np.uint16:
            a = ((a.astype(np.uint32) + 128) // 257).astype(np.uint8)
        elif a.dtype != np.uint8:
            raise SystemExit('unexpected dtype %s in %s' % (a.dtype, p))
        np.save(c, a[..., :3])
    return np.load(c, mmap_mode='r')


def master(tag):
    p = path_of(tag, 'master')
    try:
        return tifffile.memmap(str(p), mode='r')
    except Exception:  # noqa: BLE001 - compressed or tiled: read whole
        return tifffile.imread(str(p))


def master_white(tag):
    p = path_of(tag, 'master')
    with tifffile.TiffFile(str(p)) as t:
        d = t.pages[0].description or ''
    m = re.search(r'"white"\s*:\s*([0-9.eE+-]+)', d)
    if m:
        return float(m.group(1)), d
    return None, d


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


WHITE_SCALE = 1.0


def get(tag, src, x, y, w, h):
    if src == 'master':
        m = master(tag)
        white, _ = master_white(tag)
        if white is None:
            white = float(np.percentile(m[::16, ::16, 1], 99.9))
        white *= WHITE_SCALE
        a = np.asarray(m[y:y + h, x:x + w, :3], dtype=np.float32) / white
        return (srgb(a) * 255 + 0.5).astype(np.uint8)
    return np.asarray(cache8(tag, src)[y:y + h, x:x + w])


def finish(a, zoom, stretch):
    if stretch != 1:
        a = np.clip(a.astype(np.float32) * stretch, 0, 255).astype(np.uint8)
    if zoom != 1:
        a = np.repeat(np.repeat(a, zoom, axis=0), zoom, axis=1)
    return a


def main():
    global WHITE_SCALE
    op = sys.argv[1]
    kv = dict(s.split('=', 1) for s in sys.argv[2:] if '=' in s)
    WHITE_SCALE = float(kv.get('white', 1))
    pos = [s for s in sys.argv[2:] if '=' not in s]
    if op == 'overview':
        tag = pos[0]
        a = cache8(tag, kv.get('src', 'dev'))
        h, w = a.shape[:2]
        step = max(1, w // 1400)
        # box average for orientation
        hh, ww = (h // step) * step, (w // step) * step
        b = np.asarray(a[:hh, :ww]).reshape(hh // step, step, ww // step, step, 3).mean(axis=(1, 3)).astype(np.uint8)
        out = SH / ('%s-overview.jpg' % tag)
        Image.fromarray(b).save(out, quality=88)
        print(out, w, h, 'reduced by', step)
    elif op == 'crop':
        tag, x, y = pos[0], int(pos[1]), int(pos[2])
        size, zoom, src = int(kv.get('size', 400)), int(kv.get('zoom', 1)), kv.get('src', 'dev')
        stretch = float(kv.get('stretch', 1))
        a = finish(get(tag, src, x, y, size, size), zoom, stretch)
        name = kv.get('name') or '%s-%s-x%d-y%d-s%d%s%s.png' % (tag, src, x, y, size, '-x%dview' % zoom if zoom != 1 else '',
                                                              ('-stretch%g' % stretch if stretch != 1 else '') + ('-white%g' % WHITE_SCALE if WHITE_SCALE != 1 else ''))
        Image.fromarray(a).save(SH / name)
        print(SH / name)
    elif op == 'pair':
        (ta, sa), (tb, sb) = pos[0].split(':'), pos[1].split(':')
        x, y = int(pos[2]), int(pos[3])
        size, zoom = int(kv.get('size', 200)), int(kv.get('zoom', 2))
        stretch = float(kv.get('stretch', 1))
        a = finish(get(ta, sa, x, y, size, size), zoom, stretch)
        b = finish(get(tb, sb, x, y, size, size), zoom, stretch)
        gap = np.full((a.shape[0], 4, 3), 255, np.uint8)
        name = kv.get('name') or '%s-%s-vs-%s-%s-x%d-y%d-s%d-x%dview.png' % (ta, sa, tb, sb, x, y, size, zoom)
        Image.fromarray(np.concatenate([a, gap, b], axis=1)).save(SH / name)
        print(SH / name)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
