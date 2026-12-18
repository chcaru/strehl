"""Lane no-drop: how long a waiting request waits after the answer to the one before it, from the desktop's own log
lines (each with its clock time) in the driver's records.

For every request logged as "queued ... (id)", the time from the "accepted" or "refused" line of the request answered
just before it to its own answer line. That is the gap the client thread leaves before it sends the waiting request,
plus that request's own round trip to the host (a few milliseconds on the demo host for a lens move or a hold
request, which the host answers before acting).

    python -I gaps.py RUN.json [RUN.json ...]
"""
import datetime
import json
import re
import statistics
import sys

LINE = re.compile(r'^(\d\d:\d\d:\d\d\.\d{3}) capture request (\w+) (.*)$')
ID = re.compile(r'\(([0-9A-Za-z-]{8})\)')


def at(clock):
    return datetime.datetime.strptime(clock, '%H:%M:%S.%f')


rows = []
for path in sys.argv[1:]:
    r = json.load(open(path, encoding='utf-8'))
    answered = []  # (time, id)
    queued = []
    for line in r.get('desktop_log') or []:
        m = LINE.match(line)
        if not m:
            continue
        clock, what, rest = m.groups()
        found = ID.search(rest)
        rid = found.group(1) if found else None
        if what in ('accepted', 'refused') and rid:
            answered.append((at(clock), rid))
        elif what == 'queued' and rid:
            queued.append(rid)
    gaps = []
    for rid in queued:
        mine = [i for i, (_, a) in enumerate(answered) if a == rid]
        if mine and mine[0] > 0:
            gaps.append((answered[mine[0]][0] - answered[mine[0] - 1][0]).total_seconds())
    rows.append((path.rsplit('\\', 1)[-1].rsplit('/', 1)[-1], r.get('receiver'), gaps))
for name, mode, gaps in rows:
    print('%-34s receiver %-7s waiting requests %2d  gaps s %s' % (name, mode, len(gaps), [round(g, 3) for g in gaps]))
for mode in sorted({m for _, m, _ in rows}, key=str):
    all_gaps = [g for _, m, gs in rows if m == mode for g in gs]
    if all_gaps:
        print('receiver %-7s n %3d  median %.3f s  min %.3f  max %.3f' % (
            mode, len(all_gaps), statistics.median(all_gaps), min(all_gaps), max(all_gaps)))
