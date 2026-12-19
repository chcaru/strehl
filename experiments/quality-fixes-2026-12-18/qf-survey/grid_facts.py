"""Lane qf-survey: the facts of a calibration survey's grid, read only from its journal and manifest.

    python -I grid_facts.py RUN_FOLDER

Prints each ordinal's focus target and shutter code, the long-only positions, the cluster (the run of
positions at the smallest spacing), the grid spacing, the first and last positions, and the time from the
first frame to the last. Nothing is written.
"""
import json
import sys
from collections import Counter
from pathlib import Path

run = Path(sys.argv[1])
man = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
focus = {}
shutter = {}
frame_ms = {}
for line in (run / 'events.jsonl').read_text(encoding='utf-8').splitlines():
    e = json.loads(line)
    d = e.get('data') or {}
    if e['event'] == 'focus_intent':
        focus[d['ordinal']] = d['target']
    elif e['event'] == 'exposure_intent':
        shutter[d['ordinal']] = d['shutter']
    elif e['event'] in ('capture_buffered', 'capture_complete') and 'ordinal' in d:
        frame_ms.setdefault(d['ordinal'], e['unix_ms'])
positions = man['focus_positions']
print('positions', len(positions), 'first', positions[0], 'last', positions[-1])
# A position without its own exposure_intent keeps the camera's previous shutter.
codes = []
last = None
for i in range(len(positions)):
    last = shutter.get(i, last)
    codes.append(last)
print('codes', Counter(codes).most_common())
by_pos = {}
for p, c in zip(positions, codes):
    by_pos.setdefault(p, []).append(c)
singles = sorted(p for p, cs in by_pos.items() if len(cs) == 1)
pairs = sorted(p for p, cs in by_pos.items() if len(cs) >= 2)
gaps = Counter(b - a for a, b in zip(sorted(by_pos), sorted(by_pos)[1:]))
print('distinct positions', len(by_pos), 'pairs', len(pairs), 'long-only', len(singles))
print('gaps between distinct positions', gaps.most_common(8))
small = min(gaps)
run_ = []
best = []
srt = sorted(by_pos)
for a, b in zip(srt, srt[1:]):
    if b - a <= small + 1:
        run_ = run_ or [a]
        run_.append(b)
        if len(run_) > len(best):
            best = list(run_)
    else:
        run_ = []
print('cluster (closest run)', len(best), best[:3], '...', best[-3:])
if frame_ms:
    t = sorted(frame_ms.values())
    print('frames timed', len(t), 'first to last s', round((t[-1] - t[0]) / 1000, 1))
print('json', json.dumps({'positions': positions, 'codes': codes}))
