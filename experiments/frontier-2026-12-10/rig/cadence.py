"""Capture cadence from the host's journals: how long one group takes against its shutter time.

For every capture registered tonight (captures.json), read events.jsonl and report, per run, the median
period between consecutive groups and the split of one group into its journal phases (focus_intent ->
focus_complete -> capture_intent -> capture_buffered -> next focus_intent). Then fit
period = overhead + shots x shutter over the four-shot runs.

    python cadence.py [out.json]
"""
import json
import pathlib
import statistics
import sys

REG = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')


def phases(folder):
    p = pathlib.Path(folder) / 'events.jsonl'
    if not p.exists():
        return None
    ev = [json.loads(l) for l in p.open(encoding='utf-8') if l.strip()]
    groups = {}
    for e in ev:
        o = e.get('data', {}).get('ordinal')
        if o is None:
            continue
        groups.setdefault(o, {})[e['event']] = e['unix_ms']
    rows = []
    keys = sorted(groups)
    for a, b in zip(keys, keys[1:]):
        g, n = groups[a], groups[b]
        if not all(k in g for k in ('focus_intent', 'focus_complete', 'capture_intent', 'capture_buffered')):
            continue
        if 'focus_intent' not in n:
            continue
        rows.append({
            'period': (n['focus_intent'] - g['focus_intent']) / 1000,
            'focus': (g['focus_complete'] - g['focus_intent']) / 1000,
            'arm': (g['capture_intent'] - g['focus_complete']) / 1000,
            'capture': (g['capture_buffered'] - g['capture_intent']) / 1000,
            'after': (n['focus_intent'] - g['capture_buffered']) / 1000,
        })
    return rows


def main():
    reg = json.loads(REG.read_text())['captures']
    out = []
    for r in reg:
        rows = phases(r['folder'])
        if not rows or len(rows) < 3:
            continue
        ts = sorted(set(r.get('shutters_s') or []))
        if len(ts) != 1:
            continue
        med = {k: round(statistics.median(x[k] for x in rows), 3) for k in rows[0]}
        out.append({'tag': r['tag'], 'shots': r.get('shots'), 'shutter_s': ts[0], 'iso': r.get('iso'),
                    'groups': len(rows) + 1, 'same_position': len(set(r.get('positions') or [])) == 1, **med})
    print('%-18s %5s %7s %4s %7s %6s %6s %8s %6s  %s' % ('tag', 'shots', 'T', 'n', 'period', 'focus', 'arm',
                                                       'capture', 'after', 'overhead = period - shots x T'))
    for o in out:
        o['overhead'] = round(o['period'] - o['shots'] * o['shutter_s'], 3)
        print('%-18s %5d %7.3f %4d %7.2f %6.2f %6.2f %8.2f %6.2f  %.2f%s' % (
            o['tag'], o['shots'], o['shutter_s'], o['groups'], o['period'], o['focus'], o['arm'], o['capture'],
            o['after'], o['overhead'], '  (one position)' if o['same_position'] else ''))
    four = [o for o in out if o['shots'] == 4]
    if len(four) >= 3:
        # least squares: period = a + b T
        n = len(four)
        sx = sum(o['shutter_s'] for o in four)
        sy = sum(o['period'] for o in four)
        sxx = sum(o['shutter_s'] ** 2 for o in four)
        sxy = sum(o['shutter_s'] * o['period'] for o in four)
        b = (n * sxy - sx * sy) / (n * sxx - sx * sx)
        a = (sy - b * sx) / n
        print('four-shot fit over %d runs: period = %.2f s + %.2f x T' % (n, a, b))
    if len(sys.argv) > 1:
        pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
