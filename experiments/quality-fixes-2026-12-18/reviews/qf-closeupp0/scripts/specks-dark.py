"""Review of qf-closeupp0: specks in the dark parts of the raw survey frames, where no glint can be mistaken for one.
python -I specks-dark.py <work dir> <out txt>
Dark: the green sum smoothed over 33 plane px is under 40 DN (20 DN a site) and so is the largest value within 60 plane
px of it, so no lit edge is near. Every bright group of sites there is counted whole, with or without a skirt."""
import sys
import cv2, numpy as np
d, out = sys.argv[1:3]
rows, share = [], []
for k in range(141):
    g = np.load('%s/g-%03d.npy' % (d, k)).astype(np.float32) - 64
    s = cv2.medianBlur(np.clip(g, 0, 60000).astype(np.uint16), 5).astype(np.float32)
    s = cv2.GaussianBlur(s, (0, 0), 8)
    bright = cv2.dilate((s > 40).astype(np.uint8), np.ones((121, 121), np.uint8))
    dark = bright == 0
    share.append(dark.mean())
    h = np.load('%s/hits-%03d.npy' % (d, k))
    y, x = h[:, 0].astype(int), h[:, 1].astype(int)
    q = dark[y // 2, x // 2] & (h[:, 2] > 60)
    for r in h[q]:
        rows.append((k, *r))
R = np.array(rows)
L = []
def say(s):
    L.append(s); print(s)
fixed = {}
for r in R:
    fixed.setdefault((int(r[1]), int(r[2])), set()).add(int(r[0]))
keep = np.array([len(fixed[(int(r[1]), int(r[2]))]) <= 2 for r in R])
say('dark share of a raw frame: mean %.3f (least %.3f, most %.3f); sites over 60 DN there %d, at sites that repeat %d' % (np.mean(share), min(share), max(share), len(R), (~keep).sum()))
R = R[keep]
# join sites within 6 of each other in the same frame
ev = []
for r in R[np.argsort(-R[:, 3])]:
    for e in ev:
        if e[0] == r[0] and abs(e[1] - r[1]) < 7 and abs(e[2] - r[2]) < 7:
            e[4] += 1; break
    else:
        ev.append([r[0], r[1], r[2], r[3], 1])
ev = np.array(ev)
# a faint real highlight shows near the same sensor place in other frames (the picture moves by a few sites a frame)
far = np.array([not any(e[0] != g[0] and np.hypot(e[1] - g[1], e[2] - g[2]) < 100 for g in ev) for e in ev])
say('events near the same place in other frames, so real light and left out: %d of %d' % ((~far).sum(), len(ev)))
ev = ev[far]
from scipy.stats import chi2
for T in (60, 100, 200):
    n = (ev[:, 3] >= T).sum()
    lo, hi = chi2.ppf(.025, 2 * n) / 2 if n else 0, chi2.ppf(.975, 2 * n + 2) / 2
    say('events over %d DN: %d in %.1f whole frames of dark area; a whole frame %.3f [%.3f, %.3f]; over the 141 frames of the stack %.0f [%.0f, %.0f]' % (
        T, n, sum(share), n / sum(share), lo / sum(share), hi / sum(share), 141 * n / sum(share), 141 * lo / sum(share), 141 * hi / sum(share)))
for e in ev[:20]:
    say('   frame %d, sensor (%d, %d): %.0f DN, sites over 60 DN %d' % (e[0], e[2], e[1], e[3], e[4]))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
