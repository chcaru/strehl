"""Reviewer qf-review-survey, rig day 12: the four kept surveys through the reader, before and after the
fix (the cluster finder's rounding slack), from each run's dump (energies of every long frame).

    python -I replay_day12.py DUMP_DIR GRID_DIR
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import replay_classify as rc  # noqa: E402
from replay_step import Data  # noqa: E402

FLAG = 6.0
FPW = 2.5
PLANNED = {'ap-pass1': (118.7, 'sweep'), 'ap-pass2': (114.1, 'lens memory'),
           'ap-pass3': (146.3, 'lens memory'), 'pass3': (116.1, 'lens memory')}


def dense_fixed(singles, tol=2):
    gaps = [b - a for a, b in zip(singles, singles[1:])]
    g0 = min(gaps)
    first = rc.run_within(singles, 2 * g0 + tol)
    if first[1] - first[0] >= 5:
        return singles[first[0]:first[1]]
    for g in sorted(set(gaps)):
        if g <= g0:
            continue
        a, b = rc.run_within(singles, 2 * g + tol)
        if b - a < 5:
            continue
        inner = sorted(y - x for x, y in zip(singles[a:b], singles[a + 1:b]))
        if 2 * inner[(len(inner) - 1) // 2] <= 3 * g:
            return singles[a:b]
    return singles[first[0]:first[1]]


def reader(D, dense, longs, planned, hold=True):
    c = D.step(dense)
    e = D.step(longs)
    falls = len(dense) >= 5 and len(dense) < len(longs) and (c['width'] is None or c['span_widths'] < FLAG)
    if not falls:
        return c, e, c['width'], 'cluster'
    inside = set(dense)
    grid = sorted(f for f in longs if f not in inside)
    gaps = sorted(b - a for a, b in zip(grid, grid[1:]))
    gs = gaps[len(gaps) // 2]
    fpw = e['width'] / gs
    if hold and fpw < FPW:
        return c, e, min(e['width'], planned), f'fall-back held (grid {gs} apart, {fpw:.2f} frames a width)'
    return c, e, e['width'], f'fall-back (grid {gs}, {fpw:.2f} a width)'


def fmt(r):
    if r['width'] is None:
        return f"none ({r['tiles']} tiles, {r['positions']} frames)"
    return f"{r['width']:.1f} step {r['step']} ({r['positions']} frames, span {r['span_widths']:.1f} widths)"


dump, grids = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
from replay_step import SAFE  # noqa: E402
for name, (planned, source) in PLANNED.items():
    D = Data(dump / f'{name}.json')
    g = json.loads((grids / f'day12-{name}-grid.json').read_text(encoding='utf-8'))
    _, _, longs, singles = rc.classify(g['positions'], g['codes'])
    assert longs == sorted(int(x) for x in D.longs), name
    eng = D.step_dense
    print(f'== {name} (planned {planned} from the {source})')
    print(f"  engine dump: dense {len(D.dense)} width {eng['width']}; port dense {fmt(D.step(D.dense))}")
    for label, dense in (('before', rc.dense_new(singles)), ('fixed', dense_fixed(singles))):
        c, e, final, how = reader(D, dense, longs, planned, hold=(label == 'fixed'))
        st = int(max(final // SAFE, 1)) if final else None
        print(f'  {label}: cluster {len(dense)} shots -> {fmt(c)}; every long {fmt(e)}; final '
              f"{final if final is None else round(final, 1)} step {st} [{how}]")
