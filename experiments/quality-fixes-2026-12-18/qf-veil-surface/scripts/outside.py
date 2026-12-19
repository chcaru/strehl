"""Lane qf-veil-surface, round 2: changes outside the targets as a share of the frame, from the review's audit.py
region list (unchanged script) and the criterion npz.

    python -I outside.py <regions.tsv> <criterion npz> [x0,y0,x1,y1 ...]

Targets (master px boxes, fixed in the record before any run): a region counts as on target when its whole box lies
inside one target box. Prints the regions outside, their summed level-1 area and that area over the level-1 frame.
"""
import sys

import numpy as np

rows = [l.rstrip('\n').split('\t') for l in open(sys.argv[1])][1:]
z = np.load(sys.argv[2])
npx = z['today1'].size
boxes = [tuple(map(int, b.split(','))) for b in sys.argv[3:]]
out_area, on_area, outs = 0, 0, []
for r in rows:
    area = int(r[2])
    x0, y0, x1, y1 = map(int, r[3].split(','))
    on = any(bx0 <= x0 and by0 <= y0 and x1 <= bx1 and y1 <= by1 for bx0, by0, bx1, by1 in boxes)
    if on:
        on_area += area
    else:
        out_area += area
        outs.append((int(r[0]), area, r[3], r[5], r[6]))
print('regions', len(rows), 'on target', len(rows) - len(outs), 'area', on_area, '| outside', len(outs), 'area',
      out_area, 'share of the frame %.4f %%' % (100.0 * out_area / npx), '(line: under 0.05 %)')
for o in outs[:15]:
    print('  outside: rank %d area %d box %s max|rel| %s mean %s' % o)
