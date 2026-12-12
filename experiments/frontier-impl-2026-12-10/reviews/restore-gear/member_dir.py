"""Review of lane restore-gear, beetle pass: the direction of a member's blur. For a member crop picture made by
member_crops.py (four 400 px panels), the fine-band (0.15-0.35 cycles/px) amplitude of each panel against panel A,
split by direction: within 22.5 degrees of the x frequency axis (detail that varies along x), the diagonals, and
within 22.5 degrees of the y axis. Motion along y during an exposure removes the y-axis detail first.

  python member_dir.py <picture.png> [...]
"""
import sys

import numpy as np
from PIL import Image

f = np.fft.fftfreq(400)
FX, FY = np.meshgrid(f, f)
FR = np.hypot(FX, FY)
ANG = np.degrees(np.arctan2(np.abs(FY), np.abs(FX)))
H = np.outer(np.hanning(400), np.hanning(400))
BAND = (FR >= 0.15) & (FR < 0.35)
DIRS = (('x', ANG <= 22.5), ('diag', (ANG > 22.5) & (ANG < 67.5)), ('y', ANG >= 67.5))

for path in sys.argv[1:]:
    im = np.asarray(Image.open(path).convert('L'), np.float32)
    p0 = None
    out = []
    for i in range(4):
        t = im[:, i * 408:i * 408 + 400]
        p = np.abs(np.fft.fft2((t - t.mean()) * H)) ** 2
        r = {k: float(p[BAND & m].sum()) for k, m in DIRS}
        p0 = p0 or r
        out.append('ABCD'[i] + ' ' + ' '.join('%s %.2f' % (k, np.sqrt(r[k] / p0[k])) for k, _ in DIRS))
    print(path.split('\\')[-1], '|', ' | '.join(out))
