"""The design's pit rule on the kept windows, at places that were written down before: how much of the sharp plane's texture
the merge holds, as it stands, by the rule and by its placebo. Of the merge itself, not of a finished picture.

    BENCH_PROGRAM=<strehl> BENCH_HOME=<a folder of your own> python -B pits.py <kept windows' folder> [<reach>]

The places: twelve on the scarab with the plane that is sharp there, picked by eye before this step
(../../quality-fixes-2026-12-18/qf-pitdiscs/round-3/scripts/twelve.py), and the beetle's P1, P2 and F1
(qf-pitfloor/scripts/raws.py). Strength is 1 where the merge has as much detail of 2 to 8 px as the sharp plane, alike is 1
where it is the same detail. The lights stay in BENCH_HOME/lights for crops.
"""
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                          # noqa: E402
from bench import pace                                                # noqa: E402
from bench.measure import _fine as fine                              # noqa: E402

HOME = pathlib.Path(os.environ['BENCH_HOME'])
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
RULE = """// only planes near the leading one may set the lowest value
fn bounds(h: Here) -> vec2f {
    return vec2f(step(abs(h.plane - field(NEAR, h)), REACH), 1.0);
}
"""
TWELVE = {(4276, 4444): 134, (3950, 3940): 142, (4137, 4517): 140, (4484, 5320): 124, (4371, 4937): 131, (3990, 4785): 144,
          (4190, 5240): 138, (4290, 4640): 134, (3960, 4561): 142, (3889, 5698): 142, (4866, 4974): 91, (4500, 4720): 126}
PLACES = {'scarab': TWELVE, 'beetle': {(4950, 3580): None, (4587, 3810): None, (3800, 3130): None}}
HALF = 24


def leading(f, where):
    """The plane that leads at 32 px, of `f`, a processor's fold under the haze switch: smoothed over its neighbours."""
    a = f.winner[4][::32, ::32]
    pad = np.pad(a, 1, mode='edge')
    rows = [pad[i:i + a.shape[0], j:j + a.shape[1]] for i in range(3) for j in range(3)]
    return np.median(rows, 0).repeat(32, 0).repeat(32, 1)[:where[0], :where[1]].astype(np.float32)


def grain(a, q):
    """Strength and likeness of `a` against the sharp plane `q`, green, moved up to a pixel."""
    f, g = (fine(np.ascontiguousarray(v[..., 1], np.float32)) for v in (a, q))
    f, best = f[8:-8, 8:-8], (-9, 0)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            z = g[8 + i:g.shape[0] - 8 + i, 8 + j:g.shape[1] - 8 + j]
            best = max(best, (np.corrcoef(f.ravel(), z.ravel())[0, 1], f.std() / z.std()))
    return best[1], best[0]


def cut(a, p, corner):
    j, i = p[0] - corner[0], p[1] - corner[1]
    h = HALF + 8
    rows, cols = (np.clip(np.arange(at - h, at + h), 0, n - 1) for at, n in zip((i, j), a.shape))
    return np.asarray(a)[np.ix_(rows, cols)]                # past what was kept, its edge goes on


def by_hand(w, open_, near, reach, shown):
    """The rule in numpy: the merge without its clamp, clamped to the planes that the rule lets. `shown` gives each kept
    plane's number as the rule sees it."""
    low, all_low, high = (np.full(open_.shape, v, np.float32) for v in (np.inf, np.inf, -np.inf))
    for k in range(len(w.numbers)):
        q = np.asarray(w.planes[k])
        np.minimum(all_low, q, out=all_low)
        np.maximum(high, q, out=high)
        may = np.abs(shown[k] - near) <= reach
        low[may] = np.minimum(low[may], q[may])
    return np.minimum(np.maximum(open_, np.where(np.isinf(low), all_low, low)), high)


store, lights = HOME / 'store', HOME / 'lights'
for d in (store, lights):
    d.mkdir(exist_ok=True)
reach = float(sys.argv[2] if len(sys.argv) > 2 else 4)
rule = RULE.replace('REACH', str(reach))
for name, places in PLACES.items():
    # Over all that was kept: some of the places lie past the square that was asked for.
    w = bench.Window(pathlib.Path(sys.argv[1], name), os.environ['BENCH_PROGRAM'], store, 1).wide
    by = dict(filled_by=w.build)
    with pace.held(f's3 pit rule, {name}', 20):
        near = leading(bench.fold(w, HAZE, on='processor', **by), w.shape)
        how = dict(rule=rule, fields={'near': near}, **by)
        arms = {'today': bench.fold(w, HAZE, **by), 'rule': bench.fold(w, HAZE, **how), 'placebo': bench.fold(w, HAZE, placebo=24, **how)}
        opened = bench.fold(w, HAZE, without='clamp', **by).light
    print(name, w.shape, 'planes', len(w.numbers))
    for arm, on in (('rule', 0), ('placebo', 24)):
        want = by_hand(w, opened, near, reach, np.roll(w.numbers, -on))
        print(f'{arm} against numpy: {np.count_nonzero(want != arms[arm].light)} of {want.size} values differ,'
              f' against the merge without a rule {np.count_nonzero(want != arms["today"].light)}')
    for arm, a in arms.items():
        print(arm, a, sep='\n  ')
        np.save(lights / f'{name}-{arm}.npy', a.light)
    np.save(lights / f'{name}-near.npy', near)
    corner = w.where(0, 0)
    for p, sharp in places.items():
        lead = float(near[p[1] - corner[1], p[0] - corner[0]])
        k = w.numbers.index(sharp if sharp is not None else int(lead))
        q = cut(w.planes[k], p, corner)
        told = '  '.join('%s %.2f/%.2f' % (arm, *grain(cut(a.light, p, corner), q)) for arm, a in arms.items())
        print(f'{p[0]},{p[1]} against plane {w.numbers[k]}, leading {lead:.0f}: {told}')
