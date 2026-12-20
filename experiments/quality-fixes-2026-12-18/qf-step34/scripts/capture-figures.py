"""qf-step34: what a close-up capture of the whole subject needs, from night 11's own records (read only).

Archive bytes per RAW by tier (base 8 s, highlight rungs) from events.jsonl and the files' sizes; seconds per
plane from the capture events' times (first focus_intent to finished); then planes, minutes and bytes for a range
at a step. The ranges are passed in (they come from the survey records, not from this capture).

    python -I capture-figures.py <capture dir> <out.txt> <lo>-<hi>[:label] ...
"""
import json
import pathlib
import statistics
import sys

cap = pathlib.Path(sys.argv[1])
ev = [json.loads(l) for l in (cap / 'events.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
out = []
frame = 0
by_tier = {}
per_plane_groups = {}
for e in ev:
    if e['event'] != 'capture_buffered':
        continue
    d = e['data']
    r = d['response']
    files = r['camera_reply']['files'] if 'camera_reply' in r else r['files']
    tier = d.get('tier')
    for i in range(len(files)):
        frame += 1
        p = cap / ('frame-%06d.ARW.straw' % frame)
        by_tier.setdefault(tier, []).append(p.stat().st_size)
    per_plane_groups.setdefault(d.get('ordinal'), []).append(tier)
total = sum(sum(v) for v in by_tier.values())
out.append('RAW archives: %d files, %d bytes (%.2f GB)' % (frame, total, total / 1e9))
for t, v in by_tier.items():
    out.append('  tier %s: %d files, mean %.1f MB, total %.2f GB' % (t, len(v), statistics.mean(v) / 1e6, sum(v) / 1e9))
base_mb = statistics.mean(by_tier['base']) / 1e6
hi_mb = statistics.mean(by_tier.get('highlight', [0])) / 1e6
ts = [e.get('t_unix_ms') or e.get('unix_ms') or e.get('time_unix_ms') for e in ev]
keys = sorted(ev[0].keys())
out.append('event keys: %s' % keys)
tkey = next((k for k in ('unix_ms', 't_unix_ms', 'time_unix_ms', 'at_unix_ms', 'ts_ms') if k in ev[0]), None)
first = next(e for e in ev if e['event'] == 'focus_intent')
fin = next(e for e in ev if e['event'] == 'finished')
planes = len(per_plane_groups)
if tkey:
    span = (fin[tkey] - first[tkey]) / 1000
    out.append('first focus_intent to finished: %.1f s over %d planes = %.2f s a plane (rungs on every second plane)'
               % (span, planes, span / planes))
per_plane_gb_17 = (4 * base_mb + 4 * hi_mb) / 1e3  # rungs (2 groups of 4) on every second plane: 4 + 8/2
per_plane_gb_kept = (4 * base_mb + 8 * hi_mb) / 1e3  # rungs on every kept plane
out.append('archive GB a plane: rungs every second plane %.3f; rungs on every plane %.3f; base only %.3f'
           % (per_plane_gb_17, per_plane_gb_kept, 4 * base_mb / 1e3))
for arg in sys.argv[3:]:
    rng, _, label = arg.partition(':')
    lo, hi = map(int, rng.split('-'))
    for step in (17, 25.5, 34, 51):
        n = int((hi - lo) // step) + 1
        out.append('%s %d-%d (%d units) step %s: %d planes' % (label, lo, hi, hi - lo, step, n))
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print('\n'.join(out))
