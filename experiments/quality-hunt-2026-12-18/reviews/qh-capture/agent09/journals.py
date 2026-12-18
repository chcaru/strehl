import json, sys, os, re, datetime

ROOT = sys.argv[1]
SECRET = re.compile(r'key|token|pair|secret|password|auth', re.I)

def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + '/' + k)
            if 'react' in k.lower():
                yield (path + '/' + k, v)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + '[%d]' % i)

def short(v, n=400):
    s = json.dumps(v, separators=(',', ':'))
    return s if len(s) <= n else s[:n] + '...'

for name in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, name, 'events.jsonl')
    if not os.path.isfile(p):
        continue
    with open(p, encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    hits = [l for l in lines if 'react' in l.lower()]
    if not hits:
        continue
    print('=' * 100)
    print(name, 'lines', len(lines))
    first = json.loads(lines[0])
    print('first event:', first.get('event'), first.get('time') or first.get('ts') or first.get('unix'))
    counts = {}
    for l in lines:
        try:
            e = json.loads(l)
        except Exception:
            continue
        ev = e.get('event')
        counts[ev] = counts.get(ev, 0) + 1
    want = ['error_correction', 'error_correction_off', 'highlight_reaction', 'check_awaited',
            'check_unanswered', 'retake', 'retake_exhausted', 'capture_buffered', 'capture_complete']
    print('counts:', {k: counts.get(k, 0) for k in want})
    for l in lines:
        try:
            e = json.loads(l)
        except Exception:
            continue
        ev = e.get('event')
        if SECRET.search(l) and ev not in ('error_correction', 'error_correction_off', 'highlight_reaction'):
            # still look for react keys, but print only the react sub-values
            for path, v in walk(e):
                print('  [react key]', ev, path, '=', short(v, 200))
            continue
        if ev in ('error_correction', 'error_correction_off', 'highlight_reaction', 'check_unanswered'):
            print('  ', short(e, 600))
        else:
            for path, v in walk(e):
                print('  [react key]', ev, path, '=', short(v, 300))
