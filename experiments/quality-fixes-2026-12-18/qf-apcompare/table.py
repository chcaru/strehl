"""qf-apcompare: tabulate geom.py's runs.

    python -I table.py <out dir> [<prefix> ...]

Per variant prefix (the name before `-r<round>`): for each compared aperture, the fine reading over every run
(min, median, max, max/min), its errors (tiles; frames and total where the engine writes them), tiles judged,
and the choices made with their count. Prints a table and writes <out dir>/table.json.
"""
import collections
import json
import pathlib
import re
import statistics
import sys


def main():
    out = pathlib.Path(sys.argv[1])
    want = sys.argv[2:]
    groups = collections.defaultdict(list)
    for p in sorted(out.glob('*.json')):
        if p.name == 'table.json':
            continue
        m = re.match(r'(.+)-r(\d)-o(\d+)(?:-ref(\d))?$', p.stem)
        if not m:
            continue
        if want and m.group(1) not in want:
            continue
        groups[(m.group(1), int(m.group(2)))].append((p.stem, json.loads(p.read_text(encoding='utf-8'))))
    rows = []
    for (variant, rnd), runs in sorted(groups.items()):
        choices = collections.Counter(c['choice'] for _, c in runs)
        reasons = collections.Counter(c['reason'] for _, c in runs)
        ctrl = [c['control']['fine'] for _, c in runs]
        per = collections.defaultdict(list)
        for name, c in runs:
            for k in c['compared']:
                per[k['f_number']].append(k)
        line = '%-14s r%d runs %2d ctrl %.3f-%.3f choices %s' % (
            variant, rnd, len(runs), min(ctrl), max(ctrl), dict(choices))
        print(line)
        row = dict(variant=variant, round=rnd, runs=len(runs), control=[min(ctrl), max(ctrl)],
                   choices=dict(choices), reasons=dict(reasons), arms={})
        for f, ks in sorted(per.items()):
            meas = [k for k in ks if k['measured']]
            fine = [k['fine'] for k in meas]
            tiles = [k['tiles'] for k in ks]
            e_t = [k['fine_error'] for k in meas]
            e_f = [k.get('fine_error_frames') for k in meas if k.get('fine_error_frames') is not None]
            e_a = [k.get('fine_error_total') for k in meas if k.get('fine_error_total') is not None]
            a = dict(measured=len(meas), of=len(ks), tiles=[min(tiles), max(tiles)])
            if fine:
                a.update(fine=[min(fine), statistics.median(fine), max(fine)],
                         spread=max(fine) / min(fine) if min(fine) > 0 else None,
                         err_tiles=[min(e_t), max(e_t)])
                if e_f:
                    a['err_frames'] = [min(e_f), max(e_f)]
                if e_a:
                    a['err_total'] = [min(e_a), max(e_a)]
            row['arms'][f] = a
            print('   f%-5d measured %2d/%2d tiles %4d-%4d' % (f, len(meas), len(ks), min(tiles), max(tiles)) + (
                '  fine %.3f / %.3f / %.3f  max/min %.2f  err tiles %.3f-%.3f%s%s' % (
                    a['fine'][0], a['fine'][1], a['fine'][2], a['spread'] or 0, a['err_tiles'][0],
                    a['err_tiles'][1],
                    '  frames %.3f-%.3f' % tuple(a['err_frames']) if 'err_frames' in a else '',
                    '  total %.3f-%.3f' % tuple(a['err_total']) if 'err_total' in a else '') if fine else ''))
        for r, n in reasons.most_common(4):
            print('     %2d x %s' % (n, r))
        rows.append(row)
    (out / 'table.json').write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
