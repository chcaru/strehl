"""Review: plane-to-plane intervals split by whether the plane took highlight groups (owner journals, read only)."""
import datetime
import json
import pathlib
import statistics as st
import sys

cap = pathlib.Path(sys.argv[1])
ev = [json.loads(l) for l in open(cap / 'events.jsonl', encoding='utf-8')]


def ts(e):
    for k in ('t', 'ts', 'time', 'at', 'wall', 'unix_ms', 'timestamp'):
        if k in e:
            t = e[k]
            if isinstance(t, str):
                return datetime.datetime.fromisoformat(t.replace('Z', '+00:00')).timestamp()
            return t / 1000.0 if t > 1e12 else t
    raise SystemExit('no time key: %s' % list(e))


pending, rows = None, []
for e in ev:
    if e['event'] == 'capture_intent':
        pending = ts(e)
    if e['event'] in ('capture_buffered', 'capture_complete'):
        f = e['data']['response']['files']
        rows.append((f[0]['plane'], f[0].get('tier', e['data'].get('tier', 'base')), pending))
first = {}
groups = {}
for p, tier, t in rows:
    if tier == 'base':
        first.setdefault(p, t)
    else:
        groups[p] = groups.get(p, 0) + 1
ps = sorted(first)
w, wo = [], []
for a, b in zip(ps, ps[1:]):
    d = first[b] - first[a]
    (w if groups.get(a) else wo).append((d, groups.get(a, 0)))
nb = st.median([d for d, _ in wo]) if wo else float('nan')
nw = st.median([d for d, _ in w]) if w else float('nan')
k = st.median([g for _, g in w]) if w else 0
print(cap.name, 'planes without groups: median %.2f s (n %d); with: median %.2f s (n %d, %d groups each); '
      'marginal per group %.2f s' % (nb, len(wo), nw, len(w), k, (nw - nb) / k if k else float('nan')))
