"""Lane qf-cutoff: the restoration's lines of each render's log, for the record.

    python -I lines.py <out.txt> <render tag> ...

Per render: the cutoffs line, the three channel lines (fitted, cube-root), the detail line (target, designed rise),
the steady line when present, and the desktop's optical-restore event. Reads C:/strehl-scratch/impl/qf-cutoff/render/
<tag>/log.txt.
"""
import re
import sys

ROOT = 'C:/strehl-scratch/impl/qf-cutoff/render/'
KEYS = ('cutoffs R/G/B', 'steady cutoff', 'detail          :', 'event=optical-restore', 'NOT RESTORED',
        'NOT APPLIED', 'folded', 'in-focus tiles of')
CHANNEL = re.compile(r'^\s+[RGB]: cutoff ')

out = open(sys.argv[1], 'w', encoding='utf-8')
for tag in sys.argv[2:]:
    out.write('== %s\n' % tag)
    for line in open(ROOT + tag + '/log.txt', encoding='utf-8', errors='replace'):
        s = line.rstrip()
        if 'event=diagnostic' in s or 'fringe-preview' in s or s.startswith('pixel shift') or \
                s.startswith('four-shot groups: 8 groups') or 'frame(s) prepared ahead' in s:
            continue
        if any(k in s for k in KEYS) or CHANNEL.match(s):
            if CHANNEL.match(s):
                s = s.split('; blend transfer')[0]
            out.write(s.strip()[:900] + '\n')
out.close()
print(open(sys.argv[1], encoding='utf-8').read())
