"""qf-specks: the light round every site the engine took, over all colours.

    python -I around.py <stack>=<render.log> [...]

For each first-look site: the larger of its own colour's background and the median of the other 24 sites of its 5 x 5,
all colours, over its excess. Lists those over 0.1."""
import re
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

for a in sys.argv[1:]:
    name, log = a.rsplit('=', 1)
    folder = sp.STACKS.get(name, name)
    B = sp.base(folder)
    where = {f.lower().split('.')[0]: (o, m, f) for o in B for m, f in enumerate(B[o]['files'])}
    S = {}
    for line in open(log, encoding='utf-8', errors='replace'):
        if line.startswith('site hits       : plane '):
            for f, x, y, v, r, e, two in re.findall(r'(\S+?)\.ARW\S* \((\d+), (\d+)\) (\d+) -> (\d+) \(\+(\d+) DN(, second look)?\)', line):
                if not two:
                    S[(f.lower(), int(x), int(y))] = (int(e), int(r) - 512)
    out = []
    for f in sorted({k[0] for k in S}):
        b = sp.decode(folder, where[f][2])
        for (g, x, y), (e, bg) in S.items():
            if g == f:
                w = b[y - 2:y + 3, x - 2:x + 3].astype(int)
                out.append((max(bg, np.median(np.delete(w.ravel(), 12))) / e, where[f][0], where[f][1] + 1, x, y, e, bg))
    out.sort(reverse=True)
    t = np.array([o[0] for o in out])
    print('%s: %d first-look sites; light round them over all colours: over 0.5 of the excess %d, over 0.25 %d, over 0.1 %d, median %.3f' % (name.rsplit('/', 1)[-1], len(t), (t >= .5).sum(), (t >= .25).sum(), (t >= .1).sum(), np.median(t)))
    for o in out:
        if o[0] >= .1:
            print('   %.2f plane %d shot %d (%d, %d) +%d DN on %d' % o)
