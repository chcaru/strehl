"""Lane frame-blur, round 2: the PC's heavy work from file times and log lines, per minute, in given windows.

  python r2_pcload.py <out.json>

Walks the lanes' scratch folders and worktrees under C:/strehl-scratch/impl (captures excluded) and counts, per
minute and per source, the files whose modification time falls in each window. A build or test writes many files
under `target/`; a render writes its log, master and cache files under a lane's `out/`. Only times are read.
Sources: `wt/<lane>/target` (builds and tests, by lane), `<lane>/...` scratch (renders, measures, by lane).
Windows (local time): the beetle stacks and the night's first half (night 3), day 2's captures, night 2's probes
and stacks.
"""
import collections
import datetime
import json
import os
import sys

ROOT = 'C:/strehl-scratch/impl'
WINDOWS = {
    'night3-first-half': ('2026-12-11 23:15', '2026-12-12 00:30'),
    'night3-beetle': ('2026-12-12 03:55', '2026-12-12 05:00'),
    'day2-dense-settle-pair': ('2026-12-11 11:35', '2026-12-11 13:45'),
    'night2': ('2026-12-11 00:50', '2026-12-11 02:35'),
}


def ts(s):
    return datetime.datetime.strptime(s, '%Y-%m-%d %H:%M').timestamp()


W = {k: (ts(a), ts(b)) for k, (a, b) in WINDOWS.items()}
lo = min(a for a, _ in W.values())
hi = max(b for _, b in W.values())
counts = {k: collections.defaultdict(collections.Counter) for k in W}


def source(path):
    rel = path[len(ROOT) + 1:].replace('\\', '/')
    parts = rel.split('/')
    if parts[0] == 'wt' and len(parts) > 2:
        return 'build:' + parts[1] if parts[2] == 'target' else 'tree:' + parts[1]
    return 'scratch:' + parts[0]


def walk(d):
    try:
        it = os.scandir(d)
    except OSError:
        return
    with it:
        for e in it:
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name in ('caps', '.git'):
                        continue
                    walk(e.path)
                else:
                    t = e.stat(follow_symlinks=False).st_mtime
                    if lo <= t < hi:
                        for k, (a, b) in W.items():
                            if a <= t < b:
                                m = datetime.datetime.fromtimestamp(t).strftime('%H:%M')
                                counts[k][source(e.path)][m] += 1
            except OSError:
                pass


walk(ROOT)
out = {k: {s: dict(sorted(c.items())) for s, c in v.items()} for k, v in counts.items()}
json.dump(out, open(sys.argv[1], 'w'), indent=1)
for k, v in out.items():
    print('==', k)
    for s, c in sorted(v.items(), key=lambda x: -sum(x[1].values())):
        print('  %-28s %6d files, minutes %s' % (s, sum(c.values()), ' '.join('%s:%d' % kv for kv in list(c.items())[:40])))
