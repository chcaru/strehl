"""Review of step-thin delta: what a plane actually took in the owner's journals (read only).

  python -I journal_time.py <capture dir>

For each capture_intent -> capture_buffered/complete pair: the group's tier, plane and wall seconds; and the
interval from one base group's start to the next base group's start (the plane's full cost: focus move, settle,
base, highlight groups, retakes). Prints medians per tier, the total from first focus to last group, and counts.
"""
import json
import pathlib
import statistics as st
import sys

cap = pathlib.Path(sys.argv[1])
ev = [json.loads(l) for l in open(cap / 'events.jsonl', encoding='utf-8')]


def ts(e):
    for k in ('t', 'ts', 'time', 'at', 'wall', 'unix_ms', 'timestamp'):
        if k in e:
            return e[k]
    return None


if ts(ev[0]) is None:
    print('keys', list(ev[0].keys()))
    sys.exit(1)
t0 = None
starts, groups = [], []
pending = None
for e in ev:
    t = ts(e)
    if isinstance(t, str):
        import datetime
        t = datetime.datetime.fromisoformat(t.replace('Z', '+00:00')).timestamp()
    elif t > 1e12:
        t = t / 1000.0
    if e['event'] == 'focus_intent' and t0 is None:
        t0 = t
    if e['event'] == 'capture_intent':
        pending = t
    if e['event'] in ('capture_buffered', 'capture_complete'):
        files = e['data']['response']['files']
        tier = files[0].get('tier', e['data'].get('tier', 'base'))
        groups.append((tier, files[0]['plane'], pending, t, e['data'].get('exposure', {}).get('shutter')))
end = groups[-1][3]
base = [g for g in groups if g[0] == 'base']
hl = [g for g in groups if g[0] != 'base']
print(cap.name, 'groups', len(groups), 'base', len(base), 'highlight', len(hl),
      'planes', len({g[1] for g in base}), 'retakes', len(base) - len({g[1] for g in base}))
print('total first focus to last group %.1f min' % ((end - t0) / 60))
print('base group intent->buffered median %.2f s' % st.median([g[3] - g[2] for g in base]))
if hl:
    print('highlight group intent->buffered median %.2f s' % st.median([g[3] - g[2] for g in hl]))
seen, firsts = set(), []
for g in base:
    if g[1] not in seen:
        seen.add(g[1])
        firsts.append(g[2])
d = [b - a for a, b in zip(firsts, firsts[1:])]
print('plane to plane (base start to next base start) median %.2f s, mean %.2f s' % (st.median(d), st.mean(d)))
