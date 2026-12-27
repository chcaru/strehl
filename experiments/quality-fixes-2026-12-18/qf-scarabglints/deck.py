"""The blind deck of the two finished pictures: python -B deck.py <new .tif> <pieces.csv of the first mix> <new folder>
The files are cut to a frame of their own, so no single shot fits them, and each card asks which side is drawn better. The dense glints are drawn by lot among the
pieces of the mask over 300 px outside the three windows, and none lies within 60 px of a place held by hand."""
from base import *
import csv, hand                                                                # noqa: E401
from bench import judge
rows = [(int(r['x']), int(r['y'])) for r in csv.DictReader(open(sys.argv[2])) if int(r['px']) > 300 and 'WINDOW' not in r['words']]; rng = np.random.default_rng(20261227); picks = []
for i in rng.permutation(len(rows)):
    x, y = rows[i]
    if all(np.hypot(x - a, y - b) > 150 for a, b in picks) and all(np.hypot(x - h[0], y - h[1]) > 60 for h in hand.HELD): picks.append((x, y))
    if len(picks) == 10: break
print('picked, of the merge:', picks)
d = judge(sys.argv[3], {'the newest finished': 'G:/strehl-work/finals-2026-12-26-second-read/green-scarab-a2.tif', 'the trial': sys.argv[1]}, picked=[('dense glints', (x + 44, y - 181)) for x, y in picks], many={'by lot': 12, 'largest': 8})
print(repr(d)); print(d.cards, 'cards', d.page, d.files[:2])
