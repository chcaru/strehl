"""qf-specks: the raw sites round one taken site, in every shot of its plane and of the planes beside it.

    python -I site.py <stack> <map> <render log> <plane> <shot> <x> <y>"""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic
import sp
name, mp, log = sys.argv[1:4]
o, m, x, y = int(sys.argv[4]), int(sys.argv[5]) - 1, int(sys.argv[6]), int(sys.argv[7])
folder = sp.STACKS.get(name, name)
pic.CFG['x'] = dict(log=log, map=mp)
pl = pic.Place('x')
B = sp.base(folder)
order = sorted(B)
i = order.index(o)
np.set_printoptions(linewidth=200)
X, Y = pl.to_master(i, m, x, y)
print('master (%.1f, %.1f), colour %s' % (X, Y, ('red', 'green', 'blue')[int(sp.colour(x, y))]))
bx, by = x + sp.SEQ[m][1], y + sp.SEQ[m][0]
for j in (i - 1, i, i + 1):
    u, v = (bx, by) if j == i else [int(round(float(t))) for t in pl.to_sensor(j, X, Y)]
    for k, f in enumerate(B[order[j]]['files']):
        a = sp.decode(folder, f)
        cx, cy = u - sp.SEQ[k][1], v - sp.SEQ[k][0]
        print('plane %d shot %d centre (%d, %d)%s' % (order[j], k + 1, cx, cy, '  <- taken' if (j, k) == (i, m) else ''))
        print(a[cy - 4:cy + 5, cx - 4:cx + 5])
