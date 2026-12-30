"""Clauses that no test of the lane asks (removals.py), tried by hand: do they work? Fixed before the run.
A cover on a limb that an earlier step turned: named by its place in the FIRST picture, it must lie where that place went, within 1 px. A first picture that changed on the disk: refused. A shot: it must go along with the light, so a turn with the first picture as its own shot carries no more edges than it makes. A twin whose lender lies under the trunk: no px of the trunk may come along. A body with one bad name: none of its parts is kept."""
import json
import pathlib

import cv2
import made as M
import numpy as np
from made import A, bench, retouch, turned

a, _ = M.picture(('trunk', 'a'))
file = M.save(a)
limb = bench.field(file, 'limb', M.round_(A, 16), joints=A, edge=2)
one = retouch(file, limb, joints=turned(A, 0, -20, -20), out=M.new(), why='crooked')
spot = (A[2] + A[3]) / 2
two = retouch(one, (*spot, 6), out=M.new(), why='a speck')
i, j = np.nonzero(M.read(two).astype(int).sum(2) != M.read(one).astype(int).sum(2))
goal = (turned(A, 0, -20, -20)[2] + turned(A, 0, -20, -20)[3]) / 2
print('a cover named at %s of the first picture lies at (%.1f, %.1f); the turned place is %s; .where of it: %s' % (spot.round(1), j.mean(), i.mean(), goal.round(1), two.where(*goal)))

alone = M.new()
alone.write_bytes(pathlib.Path(file).read_bytes())
r = retouch(alone, (450, 340, 8), out=M.new(), why='a speck')
b = a.copy()
b[5, 5] = 9000
alone.unlink()
M.tifffile.imwrite(alone, b, photometric='rgb')
M.say('the first picture changed since, and a step is taken out', lambda: r.without(1, out=M.new()))
M.say('the first picture changed since, and a step is added', lambda: retouch(r, (460, 340, 8), out=M.new(), why='a speck'))

r = retouch(file, limb, joints=turned(A, 0, -20, -20), out=M.new(), why='crooked', sharp=file)
print('with the first picture as its own shot, an inner turn:', repr(r.edges).splitlines()[0][:200])
r = retouch(one, (*spot, 6), out=M.new(), why='a speck', sharp=file)
print('the same shot at a second step:', repr(r.edges).splitlines()[0][:200])

c, _ = M.picture(('a', 'trunk'))
file = M.save(c)
stub = bench.field(file, 'body', {'limb': dict(points=M.round_(A, 14), hangs_on='trunk', joints=A, edge=2), 'trunk': dict(points=M.egg(), edge=2),
                                  'far': dict(points=M.round_(A[:, :] * (1, 1) + (0, 170), 14), joints=A + (0, 170), edge=2)})
r = M.say('a part that lies under the trunk lends its light to a place below', lambda: retouch(file, stub['far'], by=stub['limb'], out=M.new(), why='torn off'))
if r is not None:
    v = M.read(r).astype(float) / 257
    new = (np.abs(v - c / 257.).max(-1) > 2) & (r.marks > 0)
    green = (v[..., 1] > v[..., 0]) & (v[..., 1] > v[..., 2]) & (v.max(-1) > 40)
    print('   px that were laid:', int(new.sum()), '; of them of the colour of the trunk:', int((new & green).sum()), '; told:', r.steps[-1].get('told'))

S = bench.stack('made')
before = sorted(getattr(S, 'masks', {}) or {})
M.say('a body with one bad name on a stack', lambda: bench.field(S, 'body', {'good leg': dict(points=[(20, 20), (60, 20), (60, 60)]), 'master': dict(points=[(20, 20), (60, 20), (60, 60)])}))
print('   kept masks before and after:', before, sorted(getattr(S, 'masks', {}) or {}))
