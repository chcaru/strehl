"""Per-plane capture times of a stack from its journal (events.jsonl), read-only.

  python timeline.py <stack dir>

Prints, per ordinal: target, the base group the render uses (last complete base group),
its capture time (min from created), how far it sits out of time order against its
neighbours, and its highlight groups' times.
"""
import json
import sys

d = sys.argv[1]
ev = []
for line in open(d + '/events.jsonl', encoding='utf-8'):
    try:
        ev.append(json.loads(line))
    except Exception:
        pass
t0 = ev[0]['unix_ms']
power = [e['data'] for e in ev if e['event'] == 'camera_power']
planes = {}
for e in ev:
    if e['event'] not in ('capture_buffered', 'capture_complete'):
        continue
    dd = e['data']
    o = dd['ordinal']
    tier = dd.get('tier') or 'base'
    files = dd['response'].get('files') or []
    p = planes.setdefault(o, {'target': dd['target'], 'base': [], 'hl': []})
    (p['base'] if tier == 'base' else p['hl']).append(((e['unix_ms'] - t0) / 60000.0, len(files), dd.get('exposure')))
print(d, 'camera_power', power, 'planes', len(planes))
times = []
for o in sorted(planes):
    p = planes[o]
    used = p['base'][-1][0] if p['base'] else float('nan')
    times.append(used)
gaps = [times[k + 1] - times[k] for k in range(len(times) - 1)]
med = sorted(gaps)[len(gaps) // 2]
print('median plane interval s', round(med * 60, 2), 'duration min', round(times[-1] - times[0], 2))
for k, o in enumerate(sorted(planes)):
    p = planes[o]
    # out of time order: the used time against the mean of its neighbours' times
    nb = [times[q] for q in (k - 1, k + 1) if 0 <= q < len(times)]
    lag = (times[k] - sum(nb) / len(nb)) * 60
    flag = ''
    if len(p['base']) > 1 or abs(lag) > 3 * med * 60:
        flag = ' <-- retake/out of order' if len(p['base']) > 1 else ' <-- gap'
    if flag or k < 3 or k == len(times) - 1:
        print(f"{o:4d} target {p['target']:6d} used {times[k]:7.3f} min, base groups {len(p['base'])}, lag vs neighbours {lag:+6.1f} s, hl {[round(h[0] - times[k], 3) * 60 for h in p['hl']]}{flag}")
