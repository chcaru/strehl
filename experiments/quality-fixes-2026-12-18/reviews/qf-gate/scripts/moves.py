"""Reviewer qf-review-gate, attack 2: tabulate qr_move_gain_map's two arms.

    python -I moves.py <moves-off.txt> <moves-on.txt>

Codes: P pass, L local motion, U unmeasurable, M pairs misregistered, S parities, D light changed (bound), ? other.
Per texture and axis, one row per move, one column per gain: off/on. Then: every cell where the arms differ, every
cell where off refuses and on passes at gain 1.00, and per texture and axis the smallest move refused in each arm at
each gain.
"""
import re
import sys
from collections import defaultdict


def code(v):
    for k, c in (('-> pass', 'P'), ('witness: pass', 'P'), ('disagree locally', 'L'), ('unmeasurable', 'U'), ('misregistered', 'M'),
                 ('CFA parities', 'S'), ('differ in light', 'D')):
        if k in v:
            return c
    return '?'


def load(p):
    out = {}
    for line in open(p, encoding='utf-8', errors='replace'):
        if not line.startswith('QR '):
            continue
        f = [x.strip() for x in line.split('|')]
        tex = f[0].split()[2].split('/')[0][-12:] + '/' + f[0].split()[2].split('/')[-1][:12]
        tag, g, verdict = f[1], f[2], f[3]
        m = re.search(r'local p99 witness ([\d.NaN]+) windows ([\d.NaN]+)', line)
        out[(tex, tag, g)] = (code(verdict), m.group(1) if m else '?', m.group(2) if m else '?', verdict)
    return out


off, on = load(sys.argv[1]), load(sys.argv[2])
keys = sorted(set(off) | set(on))
gains = sorted({k[2] for k in keys}, key=lambda s: float(s[1:]))
rows = defaultdict(dict)
for k in keys:
    rows[(k[0], k[1])][k[2]] = (off.get(k, ('-',))[0], on.get(k, ('-',))[0])
print('texture | move | ' + ' '.join('%-6s' % g for g in gains))
for (tex, tag) in sorted(rows, key=lambda t: (t[0], t[1].split()[0], float(t[1].split()[1]))):
    print('%s | %-7s | %s' % (tex, tag, ' '.join('%s/%s   ' % rows[(tex, tag)].get(g, ('-', '-')) for g in gains)))
print('\ncells where the arms differ:')
n = 0
for k in keys:
    a, b = off.get(k), on.get(k)
    if a and b and a[0] != b[0]:
        n += 1
        print('  %s %s %s: off %s (local w %s win %s) -> on %s (local w %s win %s)' % (k[0], k[1], k[2], a[0], a[1], a[2],
                                                                                     b[0], b[1], b[2]))
print('  %d cells of %d' % (n, len(keys)))
print('\noff refuses and on passes at gain 1.000:',
      [k for k in keys if k[2] == 'x1.000' and off.get(k, ('?',))[0] != 'P' and on.get(k, ('?',))[0] == 'P'])
print('\nsmallest moved patch refused, per texture, axis and gain (off / on):')
for tex in sorted({k[0] for k in keys}):
    for axis in 'xyd':
        cells = []
        for g in gains:
            res = []
            for arm in (off, on):
                ms = sorted(float(k[1].split()[1]) for k in arm if k[0] == tex and k[1].startswith(axis + ' ')
                            and k[2] == g and arm[k][0] != 'P')
                res.append('%g' % ms[0] if ms else '-')
            cells.append('%s %s/%s' % (g, res[0], res[1]))
        print('  %s %s: %s' % (tex, axis, '; '.join(cells)))
