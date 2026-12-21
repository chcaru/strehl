"""qf-lampsteps: one table of question 1 over every analysed capture (analyse.py's JSON files).

    python table.py OUT.txt NAME=RES.json [NAME=RES.json ...]
"""
import json
import sys


def pct(v):
    return '-' if v is None else '%.2f' % (100 * v)


def row(name, tier, s):
    ir, bs, ba = s.get('inside_range'), s.get('between_step'), s.get('between_abrupt')
    ps = s.get('plant_step') or {}
    f = lambda d, k: pct(d[k]) if d else '-'  # noqa: E731
    c = lambda d, k: str(d[k]) if d else '-'  # noqa: E731
    return ' | '.join([name, tier, '%d/%d' % (s['groups_measured'], s['groups']),
                       f(ir, 'median'), f(ir, 'p90'), f(ir, 'max'), c(ir, 'over_2pct'), c(ir, 'over_5pct'),
                       f(bs, 'median'), f(bs, 'p90'), f(bs, 'max'), c(bs, 'over_2pct'), c(bs, 'over_5pct'),
                       f(ba, 'max'), pct(s.get('level_range')),
                       '%.4f' % ps['recovered'] if ps else '-'])


def main():
    out = [' | '.join(['capture', 'tier', 'groups', 'inside med %', 'p90', 'max', '>2 %', '>5 %',
                       'between med %', 'p90', 'max', '>2 %', '>5 %', 'abrupt max %', 'level range %',
                       'planted 1.02 read'])]
    shift = []
    for arg in sys.argv[2:]:
        name, path = arg.split('=', 1)
        summ = json.load(open(path))['summary']
        for tier, s in summ.items():
            if isinstance(s, dict) and 'groups' in s:
                out.append(row(name, tier, s))
        sc = summ['shift_control']
        shift.append('%s shift control (2 photosites), |read - 1| max: x %s %%, y %s %%' % (
            name, pct(sc['x2']['max']) if sc['x2'] else '-', pct(sc['y2']['max']) if sc['y2'] else '-'))
        for k, d in (summ.get('base_vs_highlight_rel') or {}).items():
            shift.append('%s base / companion %s ratio over its median: |dev| median %s %%, max %s %%, >2 %% %d' % (
                name, k, pct(d['median']), pct(d['max']), d['over_2pct']))
    text = '\n'.join(out + [''] + shift) + '\n'
    open(sys.argv[1], 'w').write(text)
    print(text)


if __name__ == '__main__':
    main()
