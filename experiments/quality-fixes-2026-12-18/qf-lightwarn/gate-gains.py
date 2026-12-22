"""qf-lightwarn: the four-shot gate's own member gains (against member 1) on renders already made, read only.

    python -I gate-gains.py OUT.txt LABEL=<result.four-shot-groups.json> [...]

Per capture: the largest |gain - 1| over every member of every group in the render's record (the gains the
checker writes into its journal line, `gains`, are the same fit: `pixel_shift_cmd` GroupCheck::gains), its plane
(the record's `frame` + 1) and how many groups reach 2, 4, 6 and 10 %.
"""
import json
import sys


def main():
    out = []
    for arg in sys.argv[2:]:
        label, path = arg.split('=', 1)
        d = json.load(open(path, encoding='utf-8'))
        worst, at, n = 0.0, None, 0
        over = {2: 0, 4: 0, 6: 0, 10: 0}
        for g in d['groups']:
            gains = [m.get('gain') for m in g.get('members', []) if isinstance(m.get('gain'), (int, float))]
            if not gains:
                continue
            n += 1
            w = max(abs(x - 1.0) for x in gains)
            for k in over:
                if 100 * w >= k:
                    over[k] += 1
            if w > worst:
                worst, at = w, g.get('frame')
        line = '%-22s groups %3d | largest |gain - 1| %5.2f %% (plane %s) | groups at 2 / 4 / 6 / 10 %%: %s' % (
            label, n, 100 * worst, None if at is None else at + 1, ' / '.join(str(over[k]) for k in over))
        print(line)
        out.append(line)
    open(sys.argv[1], 'w').write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
