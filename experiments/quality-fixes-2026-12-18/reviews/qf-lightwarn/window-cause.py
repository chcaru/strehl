"""Review of qf-lightwarn: is the 16-plane window of a capture that does not warn the lamp or the lens?

    python -I window-cause.py <all-members dump dir> <key> <plane a> <plane b> [...]

From plane a to plane b the level's path is cut in two: the part inside the groups (shot 1 to shot 4 of each plane,
one focus: the lamp alone) and the part between them (shot 4 to the next plane's shot 1: the lamp and the lens).
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sums as S  # noqa: E402

d, rest = sys.argv[1], sys.argv[2:]
for key, a, b in zip(rest[::3], map(int, rest[1::3]), map(int, rest[2::3])):
    lines, x = S.load(d + '/' + key)
    g = {}
    for i, v in enumerate(lines):
        if v['tier'] == 'base' and v['used']:
            g.setdefault(v['plane'], {})[v['member']] = i
    ps = [p for p in sorted(g) if a <= p <= b and len(g[p]) == 4]
    inside = [S.step(x[g[p][1]], x[g[p][4]])[0] for p in ps[:-1]]
    between = [S.step(x[g[p][4]], x[g[q][1]])[0] for p, q in zip(ps, ps[1:])]
    big = max(between, key=abs)
    pc = lambda v: 100 * math.expm1(v)  # noqa: E731
    print('%-28s planes %3d-%3d: %+5.2f %% in all; inside the groups (lamp alone) %+5.2f %%, between them %+5.2f %% '
          '(largest one %+.2f %%); direct a to b %+5.2f %%' % (
              key[6:-4], a, b, pc(sum(inside) + sum(between)), pc(sum(inside)), pc(sum(between)), pc(big),
              pc(S.step(x[g[a][1]], x[g[b][1]])[0])))
