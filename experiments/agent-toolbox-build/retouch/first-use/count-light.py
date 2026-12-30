"""Line 0's reach by the light: every px whose light, as the last row reads it, differs between the control and the opened picture, in any colour, by any amount. How many lie outside A?

    python -B count-light.py scarab|beetle SCRATCH      the folder that open-scarab.py or open-beetle.py filled; no run of the finish

Both runs lay the same mends over the same light, and what is held differs in the fill alone, so the two kept lights differ where the lights that are read do."""
import json
import pathlib
import sys

import cv2
import numpy as np

animal, to = sys.argv[1], pathlib.Path(sys.argv[2])
A, (kept,) = {'scarab': 3, 'beetle': 7}[animal], (to / 'store/through').iterdir()
name = json.loads((kept / 'told.json').read_text('utf-8'))['light']
a, b = (np.load(f / name, mmap_mode='r') for f in (kept, to / 'opened'))
H, top = np.load(to / 'hole.npy'), 181 if animal == 'scarab' else 0
L = np.zeros(a.shape[:2], bool)
for i in range(0, len(a), 512):
    L[i:i + 512] = (np.asarray(a[i:i + 512]) != b[i:i + 512]).any(-1)
far = cv2.distanceTransform(np.uint8(~H), cv2.DIST_L2, 5)
full = np.full(L.shape, 1e9, np.float32)
full[top:top + len(H)] = far
d = full[L]
box = [int(v) for q in np.nonzero(L) for v in (q.min(), q.max())]
out = np.argwhere(L & (full > A))
print(f'{animal}: L {len(d)} px, rows and columns {box}; outside A, H grown by {A}: {len(out)}; farthest from H {d.max():.2f}')
if len(out):
    k = L & (full > A)
    off = np.abs(np.asarray(a[k], np.float32) - b[k]).max(-1) / np.maximum(np.abs(np.asarray(a[k], np.float32)).max(-1), 1e-6)
    print('   of the light there it is, 50, 90, 100 of 100 px:', np.percentile(off, (50, 90, 100)).tolist(), '; over 1 in 100:', int((off > .01).sum()), '; first', (out[:6, ::-1]).tolist())
