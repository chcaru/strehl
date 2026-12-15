"""Review of lane d6-gainmap: can Edge be seen to apply a gain map, headless?

An SDR screenshot of an SDR-base file shows the base whether or not the map is read. So the roles are turned:
the base is HDR (PQ, Rec.2020, peak 1000 nits: HORIZONTAL bars) and the alternate is SDR (sRGB: VERTICAL bars),
so the base headroom is about 2.3 and the alternate headroom 0. A viewer that applies the map on an SDR screen
(headroom 0) shows the alternate, vertical bars; a viewer that ignores it shows the base, horizontal bars.
libavif's own tonemap at headroom 0 and at the base headroom is the control that the file says what it should.

  python maptest.py make      writes maptest/ files
"""
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
AV = S / 'tools' / 'libavif-1.4.2'
D = S / 'fixtures'
D.mkdir(exist_ok=True)


def pq_encode(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def srgb_encode(y):
    y = np.clip(y, 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - 0.055)


H, W = 256, 512
yy, xx = np.mgrid[0:H, 0:W]
horiz = ((yy // 32) % 2 == 0)
vert = ((xx // 32) % 2 == 0)
nits = np.where(horiz, 1000.0, 20.0)[..., None].repeat(3, -1)          # base: HDR, horizontal bars
sdr = np.where(vert, 0.8, 0.05)[..., None].repeat(3, -1)                # alternate: SDR, vertical bars
(D / 'base-hdr-pq16.png').write_bytes(imagecodecs.png_encode(np.round(pq_encode(nits) * 65535).astype(np.uint16)))
(D / 'alt-sdr16.png').write_bytes(imagecodecs.png_encode(np.round(srgb_encode(sdr) * 65535).astype(np.uint16)))


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    print(' '.join(str(c) for c in cmd[:3]), '... exit', r.returncode, (r.stdout + r.stderr)[-600:], flush=True)
    return r


out = D / 'hdrbase-horizontal-sdralt-vertical.avif'
run([AV / 'avifgainmaputil.exe', 'combine', D / 'base-hdr-pq16.png', D / 'alt-sdr16.png', out,
     '--cicp-base', '9/16/9', '--cicp-alternate', '1/13/1', '--clli-base', '1000,500', '-q', '90', '--qgain-map', '90',
     '-y', '444', '-d', '10'])
run([AV / 'avifgainmaputil.exe', 'printmetadata', out])
for hr, name in ((0, 'h0'), (2.3, 'hbase')):
    t = D / f'tonemap-{name}.png'
    run([AV / 'avifgainmaputil.exe', 'tonemap', out, t, '--headroom', hr, '--cicp-output', '1/13/1', '-d', '8'])
    a = imagecodecs.png_decode(t.read_bytes())[..., :3].astype(float)
    # bars: vertical if columns differ more than rows
    print(name, 'column contrast %.1f row contrast %.1f' % (np.abs(np.diff(a.mean(0)[..., 1])).max(),
                                                          np.abs(np.diff(a.mean(1)[..., 1])).max()))
# the ordinary arrangement too (SDR base vertical, HDR alternate horizontal), for reference
run([AV / 'avifgainmaputil.exe', 'combine', D / 'alt-sdr16.png', D / 'base-hdr-pq16.png', D / 'sdrbase-vertical-hdralt-horizontal.avif',
     '--cicp-base', '1/13/1', '--cicp-alternate', '9/16/9', '--clli-alternate', '1000,500', '-q', '90', '--qgain-map', '90',
     '-y', '444', '-d', '10'])
# a plain PQ file of the HDR base alone, for comparison in the browser
run([AV / 'avifenc.exe', '--cicp', '9/16/9', '-r', 'full', '--clli', '1000,500', '-q', '90', '-y', '444', '-d', '10',
     D / 'base-hdr-pq16.png', D / 'plain-hdr-horizontal.avif'])
