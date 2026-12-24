"""How long the lanes waited for the device, and how long they used it.

    python queue-times.py <ledger.txt> ...      reads the lanes' run ledgers; writes nothing

A job is a tag. It waits from its first "waiting for the queue" line to its next "start" line, and runs from there to its next "exit" line.
Only ledgers in the common form are read (`<time> <tag> waiting|start|... exit`); others are counted as not read.
What this cannot see: a ledger that writes no waiting line, waits of the author for his own reading, and work outside the lock.
"""
import datetime as dt
import pathlib
import re
import sys

LINE = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\S+) (.*)$')
at = lambda s: dt.datetime.strptime(s, '%Y-%m-%d %H:%M:%S')  # noqa: E731
tot_w = tot_r = jobs = waited = 0
rows, gaps = [], []
for f in sys.argv[1:]:
    p = pathlib.Path(f)
    wait, start, w, r, n = {}, {}, 0., 0., 0
    for q in p.read_text(errors='replace').splitlines():
        m = LINE.match(q)
        if not m:
            continue
        t, tag, rest = at(m[1]), m[2], m[3]
        if rest.startswith(('waiting', 'waits')):
            wait.setdefault(tag, t)
        elif rest.startswith('start'):
            if tag in wait:
                s = (t - wait.pop(tag)).total_seconds()
                w += s
                gaps.append(s)
                waited += 1
            start[tag] = t
        elif ' exit ' in ' ' + rest and tag in start:
            r += (t - start.pop(tag)).total_seconds()
            n += 1
    if n >= 3:
        rows.append((p.parent.name if p.parent.name != 'renders' else p.parent.parent.name, n, w / 60, r / 60))
        tot_w, tot_r, jobs = tot_w + w, tot_r + r, jobs + n
print('%-26s %5s %9s %9s' % ('ledger', 'runs', 'waited', 'ran, min'))
for a in sorted(rows, key=lambda a: -a[2]):
    print('%-26s %5d %9.0f %9.0f' % a)
gaps.sort()
print('all: %d runs, %.1f h waited, %.1f h ran; waits that were logged: %d, median %.1f min, a tenth over %.1f min' % (
    jobs, tot_w / 60 / 60, tot_r / 60 / 60, waited, gaps[len(gaps) // 2] / 60, gaps[int(len(gaps) * .9)] / 60))
