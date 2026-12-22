"""Review of qf-closeupp0: decode a set of single RAWs once.

    python -I extract.py <arm.json with files list> <out dir> [stride=1]

For every frame: restore the archive (its checksum is verified by the tool), decode with rawpy (LibRaw), copy the visible
area INSIDE the context, cut the active area (32, 20, 9504 x 6336), and keep
  g-NNN.npy   the sum of the two greens of each 2 x 2 cell over black, uint16 (half-resolution plane, centred on the cell)
  hits-NNN.npy  lone bright sites: rows y, x, excess over the median of the 5 x 5 same-colour sites, the largest excess
                of the 8 touching sites, the local same-colour median, all DN over black, for excess > 40
"""
import json, pathlib, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np, rawpy

TOOL = r'C:\strehl-scratch\impl\qf-review-closeupp0\bin\strehl-raw-archive.exe'
TMP = r'C:\strehl-scratch\impl\qf-review-closeupp0\tmp'
W, H = 9504, 6336


def decode(folder, name):
    with tempfile.TemporaryDirectory(dir=TMP) as t:
        subprocess.run([TOOL, 'restore', str(pathlib.Path(folder) / (name + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            v = r.raw_image_visible.copy()
            assert v.shape[1] >= W + 32 and v.shape[0] >= H + 20, v.shape
    return v[20:20 + H, 32:32 + W]


def excess(raw):
    """Excess over the 5 x 5 same-colour median, each colour plane filtered on its own as a 2-D plane."""
    e = np.empty(raw.shape, np.float32)
    med = np.empty(raw.shape, np.float32)
    for y in (0, 1):
        for x in (0, 1):
            p = np.ascontiguousarray(raw[y::2, x::2]).astype(np.uint16)
            m = cv2.medianBlur(p, 5)
            e[y::2, x::2] = p.astype(np.float32) - m
            med[y::2, x::2] = m.astype(np.float32) - 512
    return e, med


def hits(raw, thr=40):
    e, med = excess(raw)
    k = np.ones((3, 3), np.uint8); k[1, 1] = 0
    near = cv2.dilate(e, k)
    q = e > thr
    y, x = np.nonzero(q)
    return np.c_[y, x, e[q], near[q], med[q]].astype(np.float32)


def one(a):
    k, folder, name, out = a
    r = decode(folder, name)
    i = r.astype(np.int32) - 512
    g = np.clip(i[0::2, 1::2] + i[1::2, 0::2] + 64, 0, 65535).astype(np.uint16)
    np.save(pathlib.Path(out) / ('g-%03d.npy' % k), g)
    np.save(pathlib.Path(out) / ('hits-%03d.npy' % k), hits(r))
    return k, float(g.mean()) - 64


if __name__ == '__main__':
    arm = json.load(open(sys.argv[1]))
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    jobs = [(k, arm['capture'], f[1], str(out)) for k, f in enumerate(arm['files'])]
    with ProcessPoolExecutor(8) as ex:
        lv = [r for r in ex.map(one, jobs)]
    json.dump(dict(files=arm['files'], level=lv), open(out / 'index.json', 'w'))
    print(len(lv), 'frames; mean green sum DN first, middle, last', lv[0], lv[len(lv) // 2], lv[-1])
