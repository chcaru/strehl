"""qf-lightwarn: the scan's readings per capture, and their distribution.

    python -I scan-table.py <summary.jsonl> <out.txt>

One row per capture read (`scan.py`): its folder (the corpus root shortened), planes read, the largest step between
neighbouring planes (percent, and its planes), the largest change over at most 16 planes (from links of one and of
four planes, the smaller), the range over the stack, and whether it warns (S step, W window). Captures with fewer
than two planes read have no reading and are counted only. Then the distribution of each reading over captures
with a reading (quantiles), and the rows that warn.
"""
import json
import sys

ROOTS = [('D:\\StrehlCaptures\\', 'D:'), ('C:\\strehl-scratch\\impl\\rig\\caps\\', 'rig'),
         ('C:\\strehl-scratch\\frontier\\caps\\', 'frontier'), ('C:\\strehl-scratch\\impl\\qf-rigsessions\\', 'rigsessions\\')]


def short(path):
    for a, b in ROOTS:
        if path.startswith(a):
            return b + '\\' + path[len(a):] if not b.endswith('\\') else b + path[len(a):]
    return path


def q(v, f):
    v = sorted(v)
    return v[min(len(v) - 1, int(f * (len(v) - 1) + 0.5))]


def main():
    rows = [json.loads(x) for x in open(sys.argv[1], encoding='utf-8') if x.strip()]
    out = []
    read = [r for r in rows if r.get('exit') == 0 and (r.get('neighbours') or 0) > 0]
    none = [r for r in rows if r not in read]
    out.append('captures scanned %d; with a reading (two neighbouring planes or more) %d; without %d '
               '(errors %d); inputs unchanged: %s' % (
                   len(rows), len(read), len(none), sum(r.get('exit') != 0 for r in rows),
                   all(r.get('input_unchanged') for r in rows)))
    for key, name in (('largest_step_pct', 'step'), ('window16_pct', 'window'), ('range_pct', 'range')):
        v = [r[key] for r in read if r.get(key) is not None]
        out.append('%-6s n %3d | median %5.2f | 90 %% %5.2f | 99 %% %5.2f | max %6.2f %%' % (
            name, len(v), q(v, 0.5), q(v, 0.9), q(v, 0.99), max(v)))
    out.append('')
    out.append('%-62s %6s %6s %-9s %6s %6s %s' % ('capture', 'planes', 'step', 'at', 'window', 'range', 'warns'))
    for r in sorted(read, key=lambda r: -(r.get('largest_step_pct') or 0)):
        warns = ('S' if r.get('step_warns') else '') + ('W' if r.get('window_warns') else '')
        out.append('%-62s %6d %6.2f %-9s %6s %6s %s' % (
            short(r['path'])[:62], r['planes'], r['largest_step_pct'],
            '%s-%s' % tuple(r['largest_step_planes']) if r.get('largest_step_planes') else '-',
            '%.2f' % r['window16_pct'] if r.get('window16_pct') is not None else '-',
            '%.2f' % r['range_pct'] if r.get('range_pct') is not None else '-', warns))
    out.append('')
    out.append('without a reading:')
    for r in none:
        out.append('  %s planes %s exit %s %s' % (short(r['path']), r.get('planes'), r.get('exit'),
                                                 (r.get('error') or '')[:120].replace('\n', ' ')))
    open(sys.argv[2], 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('\n'.join(out[:5]))


if __name__ == '__main__':
    main()
