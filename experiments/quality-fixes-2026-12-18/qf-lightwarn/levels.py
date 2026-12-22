"""qf-lightwarn: one capture's light, plane by plane, from the reader's lines, and its record.

    python -I levels.py <reader lines .jsonl> <capture folder> [<from plane> <to plane>]

Per plane read: the step from the plane before (link of one plane: joint and per colour, percent), the links of
two and four planes ending there, the chained level (percent from the first plane, links of one plane), and the
step of the frame's mean light over black (green sites, every block: `mean_dn` of the reader; defocus keeps a
frame's total light, so this second reading follows the light and not the focus), the near-clip blocks, and from
the capture's events.jsonl (read only) the seconds since the first plane's capture event and the recorded shutter
and ISO when the record has them.
"""
import json
import math
import pathlib
import sys


def pct(x):
    return 100.0 * math.expm1(x)


def main():
    lines = [json.loads(x) for x in open(sys.argv[1], encoding='utf-8') if x.strip()]
    cap = pathlib.Path(sys.argv[2])
    lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10 ** 9)
    expo, when = {}, {}
    for x in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(x)
        d = e.get('data') or {}
        for f in ((d.get('response') or {}).get('files')) or []:
            p = f.get('plane')
            if p is None or f.get('member_index', 1) != 1:
                continue
            ex = d.get('exposure') or {}
            expo[p] = '%s/%s' % (ex.get('shutter'), ex.get('iso'))
            when[p] = e.get('unix_ms')
    t0 = min((t for t in when.values() if t), default=None)
    level, prev = 0.0, None
    print('%5s %7s %7s %7s %7s %7s %7s %7s %7s %7s %5s %8s  %s' % (
        'plane', 'step1', 'red', 'green', 'green2', 'blue', 'link2', 'link4', 'level', 'mean', 'clip', 'seconds',
        'shutter/iso'))
    for v in lines:
        p = v['plane']
        links = {l[0]: l for l in (v.get('light') or {}).get('links', [])}
        one = links.get(p - 1)
        if one:
            level += one[2]
        mean = v.get('mean_dn')
        g = 0.5 * (mean[1] + mean[2]) if mean else None
        mstep = math.log(g / prev) if (g and prev and prev > 0 and g > 0) else None
        prev = g
        if not (lo <= p <= hi):
            continue
        sites = one[3] if one else [None] * 4
        f = lambda x: '%7.2f' % pct(x) if x is not None else '%7s' % '-'  # noqa: E731
        t = when.get(p)
        print('%5d %s %s %s %s %s %s %s %7.2f %s %5s %8s  %s' % (
            p, f(one[2] if one else None), f(sites[0]), f(sites[1]), f(sites[2]), f(sites[3]),
            f(links[p - 2][2] if p - 2 in links else None), f(links[p - 4][2] if p - 4 in links else None),
            pct(level), f(mstep), v.get('near_clip_blocks', '-'),
            '%.1f' % ((t - t0) / 1000) if t and t0 else '-', expo.get(p)))


if __name__ == '__main__':
    main()
