"""Review qf-cutoff: two render logs compared as multisets of lines, after removing what differs by run.

    python -I logdiff.py <base log.txt> <lane log.txt>

Removed before comparing: the driver's own first lines (`capture:`, `pid`), the build line, wgpu's timestamped INFO
lines, and the progress lines whose counters follow thread completion order (`event=heartbeat`, `event=align-pair`, `event=align-pair-start`, `event=align-plane`), and lines that report time or file-cache reads (`file reads`, `folded`, `collapse+write`, `total`, any
`in <n> s` or `<n> reader-seconds`); the render's own folder name is replaced by RUN. Lines are then counted
(order ignored: worker threads interleave), and every line whose count differs is printed. Also printed: the
restoration's own lines (`optical restore :`, `detail          :`, `steady cutoff`, `event=optical-restore`) in
order, from each, and whether they are equal.
"""
import collections
import pathlib
import re
import sys

DROP = re.compile(r'^(capture: |pid |build  |\x1b\[2m\d{4}-|file reads|folded  |collapse\+write|total   |\s*$|STREHL_UI_PROGRESS event=(heartbeat|align-pair|align-pair-start|align-plane) )')
TIMEISH = re.compile(r'\b\d+(\.\d+)? ?(s|ms|reader-seconds)\b|\b\d+(\.\d+)? s per frame')


def load(p):
    run = pathlib.Path(p).parent.name
    lines = pathlib.Path(p).read_text(encoding='utf-8', errors='replace').splitlines()
    kept = []
    for ln in lines:
        if DROP.match(ln) or TIMEISH.search(ln):
            continue
        kept.append(ln.replace(run, 'RUN'))
    restore = [ln.replace(run, 'RUN') for ln in lines
               if ln.startswith(('optical restore :', 'detail          :', 'steady cutoff'))
               or 'event=optical-restore' in ln]
    return kept, restore, len(lines)


a, ra, na = load(sys.argv[1])
b, rb, nb = load(sys.argv[2])
ca, cb = collections.Counter(a), collections.Counter(b)
diff = [(ln, ca[ln], cb[ln]) for ln in sorted(set(ca) | set(cb)) if ca[ln] != cb[ln]]
print('lines: base %d, lane %d; compared %d / %d; differing distinct lines %d' % (na, nb, len(a), len(b), len(diff)))
for ln, x, y in diff[:40]:
    print('  base x%d lane x%d: %s' % (x, y, ln[:200]))
print('restoration lines: base %d, lane %d, equal %s' % (len(ra), len(rb), ra == rb))
for ln in ra:
    print('  ' + ln[:300])
