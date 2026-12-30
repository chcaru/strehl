"""The gate at the mended head. Fixed before the run: a limb that is named only from 60 px on is turned by 25 degrees from its root and makes two edges or more. Named are: none; all but one; all, each 2 px beside; all and one place that is none. Only the third may be written.
A clause that no test of the lane asks: a gate that lets everything through once one place is named stays green there (removals.py, "the gate wants each edge named")."""
import re

import made as M
import numpy as np
from made import A, bench, turned

a, _ = M.picture(('trunk', 'a'))
file, q = M.save(a), A.copy()
q[0] += (A[1] - A[0]) / np.hypot(*(A[1] - A[0])) * 60
part = bench.field(file, 'limb', M.round_(q, 14), joints=A, edge=2)


def go(name, **more):
    out = M.new()
    try:
        bench.retouch(file, part, joints=turned(A, 25, 25, 25), out=out, why='crooked', **more)
        print(f'{name}: WRITTEN', out.exists())
    except ValueError as no:
        print(f'{name}: {type(no).__name__}, a file is there: {out.exists()}; a list to paste: {bool(re.search(r"accept=.?[(]|[)], [(]", str(no)))}\n   {str(no)[:700]}')
        return no


made = go('none named').made
places = [(e.x, e.y) for e in made]
print(len(places), 'made edges')
go('all but one', accept=places[1:])
go('all but another', accept=places[:-1])
go('each 2 px beside', accept=[(x + 2, y - 2) for x, y in places])
go('all, and one that is none', accept=[*places, (5, 5)])
