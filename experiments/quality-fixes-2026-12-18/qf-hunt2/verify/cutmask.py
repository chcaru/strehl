"""h2-5: do the half removed things lie on what the finishing hand marked to become ground (its kept `cut` mask)? The lost px of a bright thing: over 60 DN above the ground in its
master and black in the chosen picture. Control: the lobes of h2-4, which the hand did not touch (0 expected)."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
mat.guard(2.4)
D = mat.G / 'agent-develop-sternocera/m/hits'
for n, x, y in (('h2-5', 2334, 1630), ('h2-5', 1910, 2306), ('h2-5', 474, 6454), ('h2-5', 446, 8156), ('h3-2', 463, 8116), ('h2-5', 918, 3970), ('control', 6082, 5065), ('control', 4507, 2066)):
    b = np.s_[y - 50:y + 50, max(x - 50, 0):x + 50]; F = mat.final('beetle', max(x - 50, 0), y - 50, b[1].stop - b[1].start, 100).max(-1) / 257; M = np.load(D / 'up.npy', mmap_mode='r')[b].max(-1) * mat.WHITE
    m = (M > np.percentile(M, 5) + (60 if n != 'control' else 15)) & (F < 2); c = [np.load(D / k, mmap_mode='r')[b] > 128 for k in ('cut.npy', 'cut-deep.npy')]
    print(n, (x, y), 'lost bright px %d, of them marked by the hand: %.0f %% (first list), %.0f %% (second list)' % (m.sum(), 100 * c[0][m].mean() if m.any() else 0, 100 * c[1][m].mean() if m.any() else 0))
