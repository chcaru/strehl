"""Review of qf-lightwarn: the survey again, by date and kind, against the lane's own table.

    python -I survey.py <lane's scan-table.txt> <dump dir> [<dump dir> ...]

One line a capture in time order: when, planes, the reading of this review's run of the lane's Tracker, whether it
warns, whether the lane's table says the same, and the kind (owner's stacks are the captures of 24 planes or more on
the capture drive before the rig nights; the rest are tests).
"""
import json
import pathlib
import re
import sys
import time


def main():
    lane = {}
    for x in open(sys.argv[1], encoding='utf-8'):
        m = re.match(r'(\S+)\s+(\d+)\s+([\d.]+) (\d+-\d+)\s+(\S+)\s+([\d.]+)(.*)', x)
        if m:
            lane[m.group(1).split('\\')[-1]] = (float(m.group(3)), m.group(5), float(m.group(6)), m.group(7).strip())
    rows = []
    for d in sys.argv[2:]:
        for x in open(d + '/summary.jsonl'):
            rows.append(json.loads(x))

    def ms(v):
        m = re.search(r'stack-(\d+)-', v['key'])
        return int(m.group(1)) if m else 1795836000000
    n = w = same = 0
    per = {}
    for v in sorted(rows, key=ms):
        r = v['reading']
        planes = int(re.search(r'planes: (\d+)', r).group(1))
        name = v['key']
        t = time.strftime('%m-%d %H:%M', time.localtime(ms(v) / 1000))
        p = v['path'].replace('\\', '/')
        kind = ('rig, night 11 and day 12' if '/day12/' in p or '/night11/' in p else 'rig session' if '/s1/caps' in p
                else 'rig, frontier' if 'frontier' in p else "owner's stack" if planes >= 24 and 'setup' not in p
                else 'small test (under 24 planes)')
        warns = v['words'] is not None
        got = lane.get(name)
        ok = got is not None and warns == bool(got[3])
        n, w, same = n + 1, w + warns, same + ok
        c = per.setdefault((kind, 'before 12-06' if t < '12-06' else '12-06 on'), [0, 0])
        c[0] += 1
        c[1] += warns
        print('%s  %-32s %4d  %-28s %s %s' % (
            t, pathlib.Path(p).name[-32:], planes, kind, 'WARNS ' if warns else '      ',
            (v['words'] or v['steady_words'] or v['summary']).replace('The light changed during this capture: ', '')
            .replace(' Check the light.', '')))
        if not ok:
            print('      LANE DIFFERS: %s' % (got,))
    print('\n%d captures, %d warn, %d agree with the lane\'s table' % (n, w, same))
    for k, (a, b) in sorted(per.items()):
        print('  %-30s %-13s %2d captures, %2d warn' % (k[0], k[1], a, b))


if __name__ == '__main__':
    main()
