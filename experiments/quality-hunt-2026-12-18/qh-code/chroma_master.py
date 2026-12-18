"""qh-code-02 on a finished master alone: where does camera RGB go negative?

    python -I chroma_master.py <master.tiff> <render.log> <x> <y> <size> <prefix>

Before the colour-difference smoothing every carried channel is clamped at zero (`merge_cmd.rs:14001`,
`Merged::value` `.max(0)`), and the restoration can take a channel at most 25 raw DN under zero
(`optical-restore.rs:2924`). The smoothing alone can put red or blue well under zero, beside a bright edge
(qh-code-02's synthetic). So in a default master taken back to camera RGB (the inverse of
`camera_to_srgb`, rebuilt from the log's XYZ->cam rows), a channel far under zero marks where the smoothing
lent colour. This counts them by distance from the silhouette and from glints. The highlight clip and
roll-off of `Render::develop` act only near the ceiling and are left out of the inverse; pixels near
the ceiling are skipped.
"""
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from chroma import cam_from_srgb, disk_dilate, read_crop  # noqa: E402

master, log, x, y, s, prefix = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
c = cam_from_srgb(log)
m = read_crop(master, x, y, s)
cam = m @ c.T
desc = open(log, encoding='utf-8', errors='replace').read()
lum = m @ np.array([0.2126, 0.7152, 0.0722])
top = np.percentile(lum, 99.99)
# The restoration's least value, -25 raw DN, times a white-balance gain of up to 3, over the range.
floor_restore = 25.0 * 3.0 / 15360.0
vis = lum > 0.02 * np.percentile(lum, 99)
glint = lum > 4 * np.percentile(lum[vis], 90)
near_ground = disk_dilate(~vis, 2) & vis      # subject side of the silhouette, 1-2 px
ground_side = disk_dilate(vis, 2) & ~vis      # ground side, 1-2 px
near_glint = disk_dilate(glint, 2) & ~glint
far = vis & ~disk_dilate(~vis, 8) & ~disk_dilate(glint, 8)
deep = ~disk_dilate(vis, 8)
ok = lum < 0.5 * top
neg = (np.minimum(cam[..., 0], cam[..., 2]) < -2 * floor_restore) & ok
print(f'crop ({x}, {y}) {s} px of {master}')
print(f'threshold: camera R or B under -{2 * floor_restore:.5f} (twice the restoration\'s floor at a white-balance gain of 3)')
for name, mask in (('ground side of the silhouette, 1-2 px', ground_side), ('subject side, 1-2 px', near_ground),
                   ('ring around glints, 1-2 px', near_glint), ('subject, 8 px from ground and glints', far),
                   ('ground, 8 px from the subject', deep)):
    n = int((mask & ok).sum())
    k = int((mask & neg).sum())
    worst = float(np.minimum(cam[..., 0], cam[..., 2])[mask & ok].min()) if n else float('nan')
    print(f'  {name:40s}: {k:8d} of {n:8d} ({100 * k / max(n, 1):6.2f} %), least R/B {worst:+.4f}')
np.save(prefix + '-neg.npy', neg)
