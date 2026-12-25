"""walk.py OUTDIR: A2 in tiles of 1200 px at native pixels, the master's x and y along the edges; tiles without the animal are left out."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crop
S = 1200
for r, y in enumerate(range(560, 9000, S)):
    for c, x in enumerate(range(330, 6330, S)):
        a = crop.cut('a', x + S // 2, y + S // 2, S)
        if (a.max(-1) > 3000).mean() < .004: continue
        im = np.zeros((S + 18, S + 40, 3), np.uint8); im[18:, 40:] = a >> 8
        for t in range(S):
            if (x + t) % 100 == 0: im[12:18, 40 + t] = 255; crop.label(im, str(x + t), (42 + t, 11), .33)
            if (y + t) % 100 == 0: im[18 + t, 34:40] = 255; crop.label(im, str(y + t), (0, 30 + t), .33)
        f = '%s/walk-%d%d.png' % (sys.argv[1], r, c); cv2.imwrite(f, im[..., ::-1]); print(f, x, y, '%.2f' % (a.max(-1) > 3000).mean())
