"""Lane step-thin: each stack's capture time from its own journal (read in place), and what a coarser step would take.

  python -I capture_time.py <cw dir> <tag>=<capture dir> ...

Capture time: first focus_intent to last capture_buffered. Planes and span from the manifest's plan. Per-plane time
is the mean over the stack (base, highlight groups every second plane, retakes and focus moves included), so a plan
with fewer planes and the same pattern takes planes x that mean (DERIVED). The C2 step offered comes from
`strehl coherent-width` on the stack's own base groups (cw/<tag>.json, field step_offered).
"""
import json
import math
import pathlib
import sys

cw = pathlib.Path(sys.argv[1])
for arg in sys.argv[2:]:
    tag, d = arg.split('=', 1)
    d = pathlib.Path(d)
    m = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
    ev = [json.loads(l) for l in open(d / 'events.jsonl', encoding='utf-8')]
    t0 = next(e['unix_ms'] for e in ev if e['event'] == 'focus_intent')
    t1 = [e['unix_ms'] for e in ev if e['event'] == 'capture_buffered'][-1]
    total = (t1 - t0) / 1000
    p = m['plan']
    span = p['end'] - p['start']
    planes = m['planned_planes']
    per = total / planes
    c = json.loads((cw / ('%s.json' % tag)).read_text())
    so = c.get('step_offered')
    rows = []
    for name, step in [('C2 offered', so), ('x2', 2 * p['step']), ('x3', 3 * p['step']), ('x4', 4 * p['step'])]:
        if not step:
            continue
        n = math.ceil(span / step) + 1
        rows.append('%s step %d: %d planes, %.0f min (saves %.0f %%)' % (name, step, n, n * per / 60,
                                                                        100 * (1 - n / planes)))
    print('%s: step %d, %d planes over %d units, %.1f min (%.1f s a plane); width W3 %.1f units; %s' % (
        tag, p['step'], planes, span, total / 60, per, c['width'] if 'width' in c else float('nan'), '; '.join(rows)))
