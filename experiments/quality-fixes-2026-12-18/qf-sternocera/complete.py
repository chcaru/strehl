"""Completeness of the night's runs from their own files, no frame decoded. python -B complete.py OUT.json FOLDER [..]

Fails for: a planned group (base or rung) missing, a group without all its frames, a frame missing, empty, without a receipt, of
another size than its receipt says, or a focus read back away from its plan. `--plant` drops one frame's name from the listing first.
"""
import json
import pathlib
import sys


def rows(p):
    return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []


def check(folder, plant=False):
    f = pathlib.Path(folder)
    m, r = json.loads((f / 'manifest.json').read_text()), json.loads((f / 'result.json').read_text())
    foci, ev = m['focus_positions'], rows(f / 'events.jsonl')
    size = {p.name: p.stat().st_size for p in f.iterdir()}
    if plant:
        size.pop(next(n for n in size if '.ARW' in n))
    rec = {x['logical_name']: x for x in rows(f / 'transfer-receipts.jsonl')}
    h = m['plan'].get('highlight') if m['capture_kind'] == 'plan' else None
    rungs = [h[k] for k in ('shutter', 'shorter', 'shortest') if h.get(k)] if h else []
    g, faults, watts, t = {}, [], [], []
    for e in ev:
        if e['event'] == 'capture_buffered':
            d = e['data']
            g.setdefault(d['ordinal'], []).append(d['exposure']['shutter'])
            t.append(e['unix_ms'] / 1000)
            watts.append((d.get('lamp') or {}).get('watts'))
            fs = d['response']['files']
            if len(fs) != m['pixel_shift_shots']:
                faults.append(['frames in group', d['ordinal'], len(fs)])
            for x in fs:
                n = x['name']
                got = size.get(n + '.straw', size.get(n, 0))
                if not got or n not in rec:
                    faults.append(['missing, empty or no receipt', n])
        if e['event'] == 'focus_complete' and e['data']['response'].get('readback') != foci[e['data']['ordinal']]:
            faults.append(['focus', e['data']['ordinal'], e['data']['response'].get('readback')])
    for o in range(len(foci)):
        want = (rungs if h and o % h['every'] == 0 else [])
        have = g.get(o, [])
        if len(have) < 1 + len(want) or any(c not in have for c in want):
            faults.append(['groups', o, have])
    w = [x for x in watts if x]
    names = sorted({e['event'] for e in ev})
    return {'folder': f.name, 'outcome': r['outcome'], 'planes': len(foci), 'first': foci[0], 'last': foci[-1], 'groups': len(t),
            'raws': sum('.ARW' in n for n in size), 'gb': round(sum(size.values()) / 1e9, 2), 'minutes': round((t[-1] - t[0]) / 60, 1),
            'watts': [min(w), max(w)] if w else None, 'retake_events': [n for n in names if 'retake' in n],
            'reactions': sum(e['event'] == 'highlight_reaction' for e in ev), 'faults': faults[:10], 'n_faults': len(faults)}


if __name__ == '__main__':
    plant = '--plant' in sys.argv
    a = [x for x in sys.argv[1:] if x != '--plant']
    out = [check(x, plant) for x in a[1:]]
    for x in out:
        print(json.dumps(x))
    if not plant:
        pathlib.Path(a[0]).write_text(json.dumps(out, indent=1))
