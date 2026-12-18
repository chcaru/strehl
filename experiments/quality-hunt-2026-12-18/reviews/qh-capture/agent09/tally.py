import json, sys, os, datetime, collections

ROOT = sys.argv[1]
rows = []
for name in sorted(os.listdir(ROOT)):
    ev = os.path.join(ROOT, name, 'events.jsonl')
    if not os.path.isfile(ev):
        continue
    kind = hl = None
    try:
        m = json.load(open(os.path.join(ROOT, name, 'manifest.json'), encoding='utf-8'))
        kind = m.get('capture_kind')
        hl = (m.get('plan') or {}).get('highlight')
    except Exception:
        pass
    c = collections.Counter()
    t0 = None
    ec = None
    off = None
    for l in open(ev, encoding='utf-8', errors='replace'):
        try:
            e = json.loads(l)
        except Exception:
            continue
        k = e.get('event')
        c[k] += 1
        t = e.get('unix_ms')
        if t0 is None and t:
            t0 = t
        if k == 'error_correction':
            ec = e['data'].get('enabled')
        if k == 'error_correction_off' and off is None:
            off = (e['data'].get('reason'), e['data'].get('ordinal'), round((t - t0) / 1000) if t and t0 else None)
    groups = c['capture_buffered'] + c['capture_complete']
    when = datetime.datetime.fromtimestamp(t0 / 1000).strftime('%Y-%m-%d %H:%M') if t0 else '?'
    react = bool(hl and hl.get('react'))
    if ec is None:
        state = 'no-ec-event'
    elif not ec:
        state = 'ec-disabled'
    elif off:
        state = 'PC-NOT-CHECKING'
    else:
        state = 'pc-checked-or-short'
    rows.append((when, name, kind, groups, ec, state, off, c['retake_intent'], c['check_awaited'], c['highlight_reaction'], react))

for r in rows:
    print('\t'.join(str(x) for x in r))
print()
cnt = collections.Counter((r[2], r[5]) for r in rows)
for k, v in sorted(cnt.items(), key=str):
    print(k, v)
