"""qf-closeupplan: what past captures really took (read only: journals, names, sizes, times).

For every capture folder given (a folder with events.jsonl), or every direct child of a given parent: planes,
groups by tier, seconds between the first focus_intent and the end, seconds a plane, retakes, holds, warm-up,
outcome, archive bytes by tier.

    python -I census.py <out.tsv> <min planes> <folder or parent> ...
"""
import json
import pathlib
import statistics
import sys


def shutter(v):
    if not v:
        return None
    a, b = v >> 16, v & 0xffff
    return a / b if b else None


def files_of(r):
    if 'camera_reply' in r:
        return r['camera_reply'].get('files') or []
    return r.get('files') or []


def read(cap):
    ev = []
    for line in (cap / 'events.jsonl').read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            ev.append(json.loads(line))
        except ValueError:
            pass
    try:
        man = json.loads((cap / 'manifest.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        man = {}
    sizes = {p.name: p.stat().st_size for p in cap.iterdir() if p.is_file()}
    tiers, shut, frame = {}, {}, 0
    ords = set()
    for e in ev:
        if e['event'] not in ('capture_buffered', 'capture_complete'):
            continue
        d = e['data']
        t = d.get('tier') or 'base'
        ords.add(d.get('ordinal'))
        for _ in files_of(d.get('response') or {}):
            frame += 1
            n = sizes.get('frame-%06d.ARW.straw' % frame) or sizes.get('frame-%06d.ARW' % frame)
            if n:
                tiers.setdefault(t, []).append(n)
        sh = shutter((d.get('exposure') or {}).get('shutter'))
        shut.setdefault(t, set()).add(sh)
    count = {}
    for e in ev:
        count[e['event']] = count.get(e['event'], 0) + 1
    first = next((e['unix_ms'] for e in ev if e['event'] == 'focus_intent'), None)
    last = ev[-1]['unix_ms'] if ev else None
    fin = next((e for e in ev if e['event'] == 'finished'), None)
    per = [e['unix_ms'] for e in ev if e['event'] == 'focus_intent']
    gaps = [(b - a) / 1000 for a, b in zip(per, per[1:])]
    secs = ((fin['unix_ms'] if fin else last) - first) / 1000 if first else 0
    plan = man.get('plan') or {}
    return {
        'name': cap.name, 'kind': man.get('capture_kind'), 'planned': man.get('planned_planes'),
        'planes': len(ords), 'shots': man.get('pixel_shift_shots'), 'step': plan.get('step'),
        'rungs': json.dumps({k: plan['highlight'][k] for k in ('every', 'shutter', 'shorter') if k in plan['highlight']})
        if plan.get('highlight') else '-',
        'base_s': '/'.join('%.3g' % s for s in sorted(x for x in shut.get('base', []) if x)) or '?',
        'minutes': round(secs / 60, 1), 's_plane': round(secs / max(1, len(ords)), 2),
        'median_gap': round(statistics.median(gaps), 2) if gaps else 0,
        'retakes': count.get('retake', 0) + count.get('retake_intent', 0) + count.get('retake_started', 0),
        'reactions': count.get('highlight_reaction', 0), 'marked': count.get('hold_marked', 0),
        'outcome': (fin or {'data': {}})['data'].get('outcome', 'none'),
        'raws': sum(len(v) for v in tiers.values()),
        'gb': round(sum(sum(v) for v in tiers.values()) / 1e9, 2),
        'mb_base': round(statistics.mean(tiers['base']) / 1e6, 1) if tiers.get('base') else '',
        'mb_max': round(max(max(v) for v in tiers.values()) / 1e6, 1) if tiers else '',
        'mb_other': round(statistics.mean(x for k, v in tiers.items() if k != 'base' for x in v) / 1e6, 1)
        if any(k != 'base' for k in tiers) else '',
        'events': ' '.join('%s=%d' % (k, v) for k, v in sorted(count.items())
                           if 'retake' in k or 'check_un' in k or 'fault' in k or 'react' in k or 'mark' in k or 'pause' in k),
    }


out, least = pathlib.Path(sys.argv[1]), int(sys.argv[2])
rows = []
for a in map(pathlib.Path, sys.argv[3:]):
    caps = [a] if (a / 'events.jsonl').is_file() else [p for p in sorted(a.iterdir()) if (p / 'events.jsonl').is_file()]
    for c in caps:
        try:
            r = read(c)
        except Exception as e:  # noqa: BLE001 - a damaged journal is reported, not hidden
            print('unreadable', c.name, e)
            continue
        if r['planes'] >= least:
            rows.append(r)
if rows:
    head = list(rows[0])
    text = '\n'.join(['\t'.join(head)] + ['\t'.join(str(r[k]) for k in head) for r in rows]) + '\n'
    out.write_text(text, encoding='utf-8', newline='\n')
    print(text)
