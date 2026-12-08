"""Summarise timing.ps1: python timing-summary.py <timing.ps1 output> <timing dir>

Per run: wall seconds (render.py's own clock around the CLI), the highlight fusion's summed
preparation seconds (the `highlights :` line; on the decoder threads, not wall time) and the fold
trace's lines for the fold thread waiting for decodes, decoder threads decoding / idle and the
highlight planning (STREHL_FOLD_TRACE=1). Then per fold and subject: median wall per arm and
refused against off.
"""
import pathlib
import re
import statistics
import sys

runs = {}
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    m = re.match(r'\.\./timing/(t-(\w+)-(\w+)-(\w+)-(\d+)) exit (\d+) ([0-9.]+) s(.*)', line.strip())
    if m:
        runs[m.group(1)] = dict(fold=m.group(2), subject=m.group(3), arm=m.group(4), code=int(m.group(6)),
                                wall=float(m.group(7)), host=m.group(8).strip(' |'))
want = ('fold thread waiting', 'decoder threads decoding', 'decoder threads idle', 'highlight', 'members 2-4')
for tag, r in sorted(runs.items()):
    log = pathlib.Path(sys.argv[2]) / tag / 'log.txt'
    text = log.read_text(encoding='utf-8', errors='replace') if log.exists() else ''
    h = re.search(r'^highlights\s+: \d\d+ planes.*?([0-9.]+) s summed', text, re.M)
    r['highlight_summed'] = float(h.group(1)) if h else None
    r['trace'] = [l.strip() for l in text.splitlines() if any(w in l for w in want) and re.search(r'\d+\.\d+ s|ms', l)]
    print(tag, 'exit', r['code'], 'wall', r['wall'], 's; highlight summed', r['highlight_summed'], 's;', r['host'])
    for l in r['trace'][:8]:
        print('    ', l[:160])
print()
for fold in ('gpu', 'cpu'):
    for subject in sorted({r['subject'] for r in runs.values()}):
        w = {a: [r['wall'] for r in runs.values() if r['fold'] == fold and r['subject'] == subject and r['arm'] == a and r['code'] == 0]
             for a in ('off', 'refused')}
        if w['off'] and w['refused']:
            off, on = statistics.median(w['off']), statistics.median(w['refused'])
            print(f'{fold} {subject}: off {w["off"]} refused {w["refused"]} -> medians {off:.1f} / {on:.1f} s, '
                  f'{100 * (on - off) / off:+.1f} %')
