"""One lane's clock without counting twice: span of its ledger, minutes with something running, minutes with something waiting and nothing running, the rest.

    python lane-time.py <ledger.txt> ...       same line format as queue-times.py. The rest is thinking, reading, scripts outside the lock, builds, and idle time: not told apart."""
import datetime as dt
import pathlib
import re
import sys

LINE = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\S+) (.*)$')
for f in sys.argv[1:]:
    L = [(dt.datetime.strptime(m[1], '%Y-%m-%d %H:%M:%S'), m[2], m[3]) for m in map(LINE.match, pathlib.Path(f).read_text(errors='replace').splitlines()) if m]
    L.sort(key=lambda a: a[0])
    n = int((L[-1][0] - L[0][0]).total_seconds()) + 1
    run, wait, W, S, runs = bytearray(n), bytearray(n), {}, {}, 0
    for t, tag, rest in L:
        s = int((t - L[0][0]).total_seconds())
        if rest.startswith(('waiting', 'waits')):
            W.setdefault(tag, s)
        elif rest.startswith('start'):
            if tag in W:
                a = W.pop(tag)
                wait[a:s] = b'\1' * (s - a)
            S[tag] = s
        elif ' exit ' in ' ' + rest and tag in S:
            a = S.pop(tag)
            run[a:s] = b'\1' * (s - a)
            runs += 1
    r, w = sum(run), sum(1 for a, b in zip(run, wait) if b and not a)
    print('%-34s span %4.0f min | runs %3d, something running %4.0f | waiting and nothing running %4.0f | the rest %4.0f' % (str(pathlib.Path(f).parent).replace('\\', '/'), n / 60, runs, r / 60, w / 60, (n - r - w) / 60))
