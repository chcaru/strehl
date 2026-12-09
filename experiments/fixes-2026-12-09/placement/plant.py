"""A planted non-rigid field (placement lane control): a copy of an in-focus report with a known field added.

  python plant.py <report dir> <out report dir> <frames n> <amp px>

Adds u_j(p) - u_i(p) to every row's measured (dx, dy), with
  u_k(p) = amp * (cos(2 pi (k / 25 + px / 1500)), sin(2 pi (k / 25 + py / 1100)))
(curved in focus position, as the measured offset is: rule 6 and its M103 amendment, with adjacent-frame
steps of about 0.25 amp, the measured scale (0.1 px) at amp 0.4; smooth over about 8 tiles). Then fieldfile.py --fit=even on the copy and heldout.py score how much of the plant the field
predicts on held-out tiles; the field's gauge (u = 0 at each tile's focus) cancels in u_j - u_i.
"""
import csv
import math
import pathlib
import shutil
import sys

rep, out, n, amp = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
pathlib.Path(out).mkdir(parents=True, exist_ok=True)
u = lambda k, x, y: (amp * math.cos(2 * math.pi * (k / 25 + x / 1500)), amp * math.sin(2 * math.pi * (k / 25 + y / 1100)))
rows = list(csv.DictReader(open(f'{rep}/infocus-tiles.csv')))
w = csv.DictWriter(open(f'{out}/infocus-tiles.csv', 'w', newline=''), fieldnames=list(rows[0]))
w.writeheader()
for r in rows:
    i, j, x, y = int(r['i']), int(r['j']), float(r['px']), float(r['py'])
    ui, uj = u(i, x, y), u(j, x, y)
    r['dx'] = repr(float(r['dx']) + uj[0] - ui[0])
    r['dy'] = repr(float(r['dy']) + uj[1] - ui[1])
    w.writerow(r)
print('planted amp', amp, 'into', len(rows), 'rows')
