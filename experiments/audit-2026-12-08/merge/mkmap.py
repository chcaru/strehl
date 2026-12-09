"""Planted warp map: the render's own map with every plane refused except the chosen ones.

  python mkmap.py <render log.txt> <cache dir> <out.warpmap.txt> <k> [<k> ...]

Finds the sidecar the render used (the cache's map whose frame count and reference match the log's
`alignment : ON (sidecar), reference frame R, N placed` line, and whose strategy is the in-focus one
when the log says `in-focus map chosen`), keeps the chosen planes' `placed` lines byte for byte and
writes every other plane as `refused audit-merge-single-plane`. Rendered with STREHL_WARPMAP=<out>,
the stack folds only those planes, each gathered through exactly the placement, resampler and
coverage of the full render (a refused frame is dropped, never merged unregistered). Single planes
rendered this way share the master's lattice, so no registration of ours stands between them.
"""
import pathlib
import re
import sys

log = pathlib.Path(sys.argv[1]).read_text(errors='replace')
cache, out = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
keep = {int(k) for k in sys.argv[4:]}
m = re.search(r'alignment +: ON \(sidecar\), reference frame (\d+), (\d+) placed', log)
ref, n = int(m.group(1)), int(m.group(2))
infocus = 'in-focus map chosen' in log
cands = []
for p in cache.glob('*.warpmap.txt'):
    t = p.read_text()
    if f'\nframes {n}\n' in t and f'\nreference {ref}\n' in t:
        strat = re.search(r'^strategy (\S+)', t, re.M).group(1)
        if ('infocus' in strat) == infocus:
            cands.append(p)
assert len(cands) == 1, cands
lines = []
for line in cands[0].read_text().splitlines():
    head = line.split(' ', 1)[0]
    if head.isdigit() and int(head) not in keep and ' placed ' in line:
        line = f'{head} refused audit-merge-single-plane'
    lines.append(line)
out.write_text('\n'.join(lines) + '\n')
print('from', cands[0].name, 'kept', sorted(keep))
