"""Candidate 17, check D: one "Both in one file" export at the Web size, read by tools already on this PC.

  python -I decode17.py <gain-map.avif> <plain SDR Web export.avif> <boxdump.py>

- The SDR side: libavif 1.4.0 inside imagecodecs decodes the file's primary image; it is compared array for array with
  the plain SDR AVIF export of the same photograph and preset (the Web preset's sRGB twin), as d6-gainmap.md did.
- The structure: the lane d6-gainmap's own parser (boxdump.py) lists the file's brands and its `tmap` item.
- The HDR side (the map applied at the file's alternate headroom) needs libavif's `avifgainmaputil`; running it was
  refused to this agent (see the record), so that half is not shown here.
"""
import subprocess
import sys

import imagecodecs
import numpy as np

gm, sdr, boxdump = sys.argv[1:4]
a = imagecodecs.avif_decode(open(gm, 'rb').read())
b = imagecodecs.avif_decode(open(sdr, 'rb').read())
print('libavif', imagecodecs.avif_version())
print('gain-map file primary:', a.shape, a.dtype, '| plain SDR export:', b.shape, b.dtype)
same = a.shape == b.shape and np.array_equal(a, b)
if not same and a.shape == b.shape:
    d = np.abs(a.astype(int) - b.astype(int))
    print('differing samples', int((d > 0).sum()), 'max', int(d.max()))
print('primary equals the plain SDR export:', same)
head = open(gm, 'rb').read(64)
print('brands:', [head[i:i + 4].decode('latin-1') for i in range(16, int.from_bytes(head[:4], 'big'), 4)])
out = subprocess.run([sys.executable, '-I', boxdump, gm], capture_output=True, text=True)
lines = out.stdout.splitlines()
print('boxdump exit', out.returncode, '; lines naming tmap:', sum('tmap' in x for x in lines))
for x in lines:
    if 'tmap' in x or 'headroom' in x.lower() or 'altr' in x:
        print('  ', x[:200])
