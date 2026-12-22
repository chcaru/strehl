"""qf-review-specks: how much of the sensor stands at which level of light (median of 5 x 5), over the run.

    python -I area.py <capture> <out npz> [short]"""
import sys

import cv2
import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap

folder = cap.CAPS.get(sys.argv[1], sys.argv[1])
g = cap.tiers(folder)[1 if len(sys.argv) > 3 else 0]
E = np.array([-1e5, 10, 30, 60, 129, 300, 1000, 1e6])
H = []
for p in sorted(g)[3::8]:
    H.append(np.histogram(cv2.medianBlur(cap.decode(folder, g[p]['files'][0]), 5), E)[0] / (cap.W * cap.H))
np.savez(sys.argv[2], edges=E, share=np.mean(H, 0), each=np.array(H), shots=4 * len(g), t=g[sorted(g)[0]]['t'])
print(np.round(np.mean(H, 0), 4), 'shots', 4 * len(g))
