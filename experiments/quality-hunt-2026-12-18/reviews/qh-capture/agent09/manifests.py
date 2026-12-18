import json, sys, os, datetime

ROOT = sys.argv[1]
names = sys.argv[2:]
for name in names:
    d = os.path.join(ROOT, name)
    try:
        m = json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8'))
    except Exception as e:
        print(name, 'no manifest', e)
        continue
    t = m.get('started_unix_ms')
    when = datetime.datetime.fromtimestamp(t / 1000).strftime('%Y-%m-%d %H:%M:%S') if t else None
    plan = m.get('plan') or {}
    b = m.get('build')
    build = b if isinstance(b, str) else (json.dumps(b)[:200] if b else None)
    print(name, when, 'kind=', m.get('capture_kind'), 'planes=', m.get('planned_planes'),
          'shots=', m.get('pixel_shift_shots'))
    print('   highlight=', json.dumps(plan.get('highlight')))
    print('   build=', build)
    ev = os.path.join(d, 'events.jsonl')
    if os.path.isfile(ev):
        counts = {}
        hostinfo = None
        for l in open(ev, encoding='utf-8', errors='replace'):
            try:
                e = json.loads(l)
            except Exception:
                continue
            k = e.get('event')
            counts[k] = counts.get(k, 0) + 1
        keep = {k: v for k, v in counts.items() if k in (
            'error_correction', 'error_correction_off', 'highlight_reaction', 'check_awaited',
            'check_unanswered', 'retake', 'retake_exhausted', 'capture_buffered', 'capture_complete',
            'highlight', 'completed', 'stopped', 'failed')}
        print('   events:', keep)
