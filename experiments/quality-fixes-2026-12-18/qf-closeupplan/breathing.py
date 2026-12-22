"""qf-closeupplan: how much the frame's scale changes with focus at the close-up, from solved warp maps (read only).

A warp map's comment gives each plane's scale against the reference plane (g). The slope per lens unit from
night 11's two maps (64 planes, step 17) is carried to a deeper stack as if it stayed constant.

    python -I breathing.py <step> <planned span> <warpmap> ...
"""
import re
import sys

step, span = float(sys.argv[1]), float(sys.argv[2])
for path in sys.argv[3:]:
    kind, rows = '?', []
    for line in open(path, encoding='utf-8'):
        if line.startswith('strategy'):
            kind = line.split()[1].split('-')[0]
        m = re.match(r'(\d+) placed .* g=(\S+)', line)
        if m:
            rows.append((int(m[1]) * step, float(m[2])))
    n = len(rows)
    mx, my = sum(x for x, _ in rows) / n, sum(y for _, y in rows) / n
    slope = sum((x - mx) * (y - my) for x, y in rows) / sum((x - mx) ** 2 for x, _ in rows)
    worst = max(abs(y - my - slope * (x - mx)) for x, y in rows)
    end = slope * span / 2
    print(f'{kind} {n} planes over {rows[-1][0]:.0f} units: g {rows[0][1]:+.5f} to {rows[-1][1]:+.5f}; slope '
          f'{slope:.3e} a unit, largest departure from a line {worst:.1e}')
    print(f'   over {span:.0f} units, reference in the middle: +-{100 * end:.1f} % at the ends; field kept about '
          f'{1 - end:.3f}; corner of a plane (2,856 plane px out) moves {2856 * end:.0f} plane px')
    print(f'   a pair 32 planes apart at step 34 (1,088 units): {100 * slope * 1088:.2f} %, '
          f'{2856 * slope * 1088:.0f} plane px at the corner; night 11 at step 17: {2856 * slope * 544:.0f}')
