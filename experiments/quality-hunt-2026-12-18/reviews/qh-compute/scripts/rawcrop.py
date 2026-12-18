"""Restore archived RAWs one at a time into scratch, decode with rawpy (raw_image_visible copied inside the
context), crop the active area, keep a CFA crop as uint16 (black NOT removed), delete the restored file.

    python -I rawcrop.py <stack dir> <first> <last> <y0> <x0> <size> <out.npz> [--map]

The archive tool is a build of this repository's strehl-raw-codec (strehl-raw-archive) in the reviewer's
scratch target folder, not the receiver's copy. Captures are read only. With --map, the first frame is
decoded whole and a map of green fine-band energy per 256 px cell is written instead (to choose the crop).
"""
import pathlib
import subprocess
import sys

import numpy as np
import rawpy

TOOL = r'C:\strehl-scratch\impl\qh-review-compute\target\release\strehl-raw-archive.exe'
TMP = pathlib.Path(r'C:\strehl-scratch\impl\qh-review-compute\tmp')
stack = pathlib.Path(sys.argv[1])
first, last = int(sys.argv[2]), int(sys.argv[3])
y0, x0, s = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
outp = sys.argv[7]
domap = '--map' in sys.argv
TMP.mkdir(parents=True, exist_ok=True)


def load(i):
    name = 'frame-%06d.ARW' % i
    src = stack / (name + '.straw')
    path = TMP / name
    if not path.exists():
        r = subprocess.run([TOOL, 'restore', str(src), '--output-dir', str(TMP)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            sz = raw.sizes
    finally:
        path.unlink()
    t, l, h, w = sz.crop_top_margin, sz.crop_left_margin, sz.crop_height, sz.crop_width
    return img[t:t + h, l:l + w], black, pat, desc


if domap:
    img, black, pat, desc = load(first)
    cfa = img.astype(np.float32) - black.mean()
    # green sites of the top-left 2 x 2 pattern
    gpos = [(yy, xx) for yy in (0, 1) for xx in (0, 1) if desc[pat[yy, xx]] == 'G']
    g = 0.5 * (cfa[gpos[0][0]::2, gpos[0][1]::2] + cfa[gpos[1][0]::2, gpos[1][1]::2])  # half-res green
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    H, W = lap.shape
    c = 128
    m = np.array([[np.sqrt((lap[i:i + c, j:j + c] ** 2).mean()) / max(g[i:i + c, j:j + c].mean(), 1)
                   for j in range(0, W - c + 1, c)] for i in range(0, H - c + 1, c)])
    lev = np.array([[g[i:i + c, j:j + c].mean() for j in range(0, W - c + 1, c)] for i in range(0, H - c + 1, c)])
    np.savez_compressed(outp, map=m, level=lev, black=black, pat=pat, desc=desc, shape=img.shape)
    idx = np.dstack(np.unravel_index(np.argsort(-m.ravel())[:15], m.shape))[0]
    for i, j in idx:
        print('cell full-res y %d x %d energy %.3f level %.0f' % (2 * c * i, 2 * c * j, m[i, j], lev[i, j]))
    sys.exit(0)
crops = []
for i in range(first, last + 1):
    img, black, pat, desc = load(i)
    crops.append(img[y0:y0 + s, x0:x0 + s].copy())
    print('frame', i, 'mean', float(crops[-1].mean()), flush=True)
np.savez(outp, crops=np.array(crops, np.uint16), black=black, pat=pat, desc=desc, origin=[y0, x0],
         frames=list(range(first, last + 1)))
print('wrote', outp)
