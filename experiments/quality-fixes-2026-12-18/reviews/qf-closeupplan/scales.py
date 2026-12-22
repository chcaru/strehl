"""Read-only: the range of frame scale (g) each solved warp map on disk covers, against the plan's 11 to 12 %."""
import pathlib
import re
import sys

rows = {}
for root in sys.argv[1:]:
    for path in pathlib.Path(root).rglob('*.warpmap.txt'):
        kind, g = '?', []
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            if line.startswith('strategy'):
                kind = line.split()[1].split('-')[0]
            m = re.match(r'(\d+) placed .* g=(\S+)', line)
            if m:
                g.append(float(m[2]))
        if len(g) > 8:
            key = (path.name.split('.')[0][:30], kind, len(g), round(min(g), 4), round(max(g), 4))
            rows.setdefault(key, path)
for k, p in sorted(rows.items(), key=lambda kv: kv[0][3] - kv[0][4]):
    print('%-32s %-4s planes %4d  g %+.4f to %+.4f  range %.2f %%   %s' % (*k, 100 * (k[4] - k[3]), p.parent))
