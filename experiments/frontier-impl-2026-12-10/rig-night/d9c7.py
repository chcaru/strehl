"""Lane rig, night 9: plan item C7 part (a), the time between shots as today. Survey runs (no hold taken) at one
focus position, f/8, ISO 100, four-shot, lamp on: 6 groups at each of 0.1, 0.4 and 1 s, one run per shutter, each
moved off D: as it ends. Then, per run, from the capture journal: the period between groups' capture intents, the
capture time (intent to buffered), and the bridge's per-object ready times ("seconds" of each file in the
capture_buffered reply: each member's exposure and its transfer together, not separable).

    python d9c7.py POS          shoot and read
    python d9c7.py read TAG...  read already registered runs
"""
import json
import pathlib
import statistics
import sys
import time

import nl
from nl import fr


def read(tag):
    row = [r for r in nl.capture_rows() if r['tag'] == tag][-1]
    ev = [json.loads(x) for x in open(pathlib.Path(row['folder']) / 'events.jsonl', encoding='utf-8') if x.strip()]
    g = {}
    for e in ev:
        d = e.get('data') if isinstance(e.get('data'), dict) else {}
        o = d.get('ordinal')
        if o is None:
            continue
        g.setdefault(o, {})[e['event']] = (e['unix_ms'], d)
    ords = sorted(o for o in g if 'capture_intent' in g[o] and 'capture_buffered' in g[o])
    periods = [(g[b]['capture_intent'][0] - g[a]['capture_intent'][0]) / 1000 for a, b in zip(ords, ords[1:])]
    caps = [(g[o]['capture_buffered'][0] - g[o]['capture_intent'][0]) / 1000 for o in ords]
    ready = []
    for o in ords:
        files = ((g[o]['capture_buffered'][1].get('response') or {}).get('camera_reply') or {}).get('files') or []
        ready.append([round(f.get('seconds'), 3) for f in files])
    gaps = [b - a for r in ready for a, b in zip(r, r[1:])]
    t = row['shutters_s'][0] if row.get('shutters_s') else None
    return {'tag': tag, 'folder': row['folder'], 'shutter_s': t, 'groups': len(ords),
            'period_median_s': round(statistics.median(periods), 3) if periods else None,
            'capture_median_s': round(statistics.median(caps), 3),
            'overhead_per_group_s': round(statistics.median(periods) - 4 * t, 3) if periods and t else None,
            'ready_first_median_s': round(statistics.median(r[0] for r in ready if r), 3),
            'ready_gap_median_s': round(statistics.median(gaps), 3) if gaps else None,
            'ready_gap_minus_shutter_s': round(statistics.median(gaps) - t, 3) if gaps and t else None,
            'ready': ready}


if __name__ == '__main__':
    nl.night.night_start()
    hb = nl.Heart()
    if sys.argv[1] == 'read':
        for tag in sys.argv[2:]:
            r = read(tag)
            print(json.dumps({k: v for k, v in r.items() if k != 'ready'}))
        sys.exit(0)
    pos = int(sys.argv[1])
    tags = []
    for t in (0.1, 0.4, 1.0):
        tag = 'c7-%g' % t
        nl.beat('c7 ' + tag)
        t0 = time.time()
        fr.repeat(tag, pos, 800, 100, 6, [t], shots=4, lamp=True,
                  what='night 9 C7 (a): 6 four-shot groups at %g s, one position, f/8, ISO 100' % t)
        fr.move(tag)
        nl.complete_rows(tag)
        tags.append(tag)
        print(json.dumps({'tag': tag, 'wall_s': round(time.time() - t0, 1)}), flush=True)
    res = [read(tag) for tag in tags]
    (nl.SCR / 'c7a.json').write_text(json.dumps(res, indent=1))
    for r in res:
        print(json.dumps({k: v for k, v in r.items() if k != 'ready'}), flush=True)
