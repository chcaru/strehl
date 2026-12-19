"""Lane qf-hdrneg: crop places by rule, fixed before any crop was looked at.

usage: pick.py <label-tile-de.npy> <width> <height> [count]
The tiles (256 px) with the highest mean dE ITP over the tile (the change today -> odd, inside the
curve's mask), taken in order, skipping any tile within two tiles of one already taken; each crop is
320 px with its origin 32 px above and left of the tile's, clamped to the frame. Prints x,y,320.
"""
import sys
import numpy as np

t = np.load(sys.argv[1])
w, h = int(sys.argv[2]), int(sys.argv[3])
count = int(sys.argv[4]) if len(sys.argv) > 4 else 3
taken = []
for k in np.argsort(t.ravel())[::-1]:
    r, c = divmod(int(k), t.shape[1])
    if any(abs(r - r2) <= 2 and abs(c - c2) <= 2 for r2, c2 in taken):
        continue
    taken.append((r, c))
    if len(taken) == count:
        break
print(' '.join(f'{min(max(c * 256 - 32, 0), w - 320)},{min(max(r * 256 - 32, 0), h - 320)},320' for r, c in taken))
