"""Join whole-depth passes into one capture folder, planes in order of focus; or split a capture into halves (the test).

    python -I join.py join OUT SRC [SRC ...] [--link]     --link: hard links to the archives instead of copies
    python -I join.py split SRC OUT_A OUT_B               planes 0,1 of every four into A, 2,3 into B (copies)
    python -I join.py base OUT SRC [--link]               the capture without its highlight groups
    python -I join.py thin OUT SRC N                      every Nth plane, from the first (copies)

After ../qf-step34/scripts/subset.py; copied from ../qf-javanica/join.py, `thin` added. A plane keeps its base group, rungs, retakes and journal entries; frames are
renumbered in the new order; receipts carry each archive's recorded hash and size under the new name. Two sources that
use the same group id get the source's number added to it. Refuses passes whose camera settings, rungs, shots or direction
differ, and planes at the same focus in two passes. Sources are only read.
"""
import json
import os
import shutil
import sys
from pathlib import Path


def lines(p):
    return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]


def load(src, keep=lambda o: True):
    """(manifest, header events, planes): a plane is (focus, [events], [archive names in its events' order])."""
    m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    r = json.loads((src / 'result.json').read_text(encoding='utf-8'))
    assert r['outcome'] == 'complete', (src, r['outcome'])
    head, planes, frame, seen, tail = [], {}, 0, False, []
    for e in lines(src / 'events.jsonl'):
        o = e.get('data', {}).get('ordinal')
        if o is None:
            (tail if seen else head).append(e)
            continue
        seen = True
        names = []
        if e['event'] == 'capture_buffered':
            n = len(e['data']['response']['files'])
            names = ['frame-%06d.ARW' % (frame + i + 1) for i in range(n)]
            assert [f['name'] for f in e['data']['response']['files']] == names, 'file names are not in order'
            frame += n
        if keep(o):
            planes.setdefault(o, []).append((e, names))
    return m, head, [(m['focus_positions'][o], src, planes[o]) for o in sorted(planes)], tail


def same_settings(ms):
    def key(m):
        h = dict(m['plan'].get('highlight') or {})
        for k in ('first_plane', 'last_plane'):
            h.pop(k, None)
        p = m['initial_status']['properties']
        return json.dumps([h, m['pixel_shift_shots'], m['plan']['step'], m['plan']['start'] < m['plan']['end']]
                          + [p.get(k, {}).get('value') for k in ('FNumber', 'IsoSensitivity', 'ShutterSpeed')], sort_keys=True)
    assert len({key(m) for m in ms}) == 1, 'the passes differ: %s' % [key(m) for m in ms]


def write(out, sources, link, note):
    """sources: load() results. Everything in one folder, planes in order of focus along the capture's direction."""
    same_settings([s[0] for s in sources])
    out.mkdir(parents=True, exist_ok=False)
    m = json.loads(json.dumps(sources[0][0]))
    up = m['plan']['start'] < m['plan']['end']
    planes = sorted((p for s in sources for p in s[2]), key=lambda p: p[0] if up else -p[0])
    foci = [p[0] for p in planes]
    assert len(set(foci)) == len(foci), 'two planes at the same focus'
    order = {id(src): i for i, src in enumerate(dict.fromkeys(p[1] for p in planes))}
    owner = {}
    receipts = {s: {r['logical_name']: r for r in lines(s / 'transfer-receipts.jsonl')} for s in {p[1] for p in planes}}
    ev, rec, frame, ladder = [], [], 0, []

    def group(g, src):
        first = owner.setdefault(g, src)
        return g if first == src else '%s-p%d' % (g, order[id(src)] + 1)
    for j, (_, src, events) in enumerate(planes):
        for e, names in events:
            e = json.loads(json.dumps(e))
            d = e['data']
            d['ordinal'] = j
            for k in ('group', 'group_id'):
                if isinstance(d.get(k), str):
                    d[k] = group(d[k], src)
            if names:
                if d.get('tier') == 'highlight' and j not in ladder:
                    ladder.append(j)
                for f, name in zip(d['response']['files'], names):
                    frame += 1
                    new = 'frame-%06d.ARW' % frame
                    a, b = src / (name + '.straw'), out / (new + '.straw')
                    os.link(a, b) if link else shutil.copy2(a, b)
                    f['name'], f['plane'], f['group_id'] = new, j + 1, group(f['group_id'], src)
                    rec.append({**receipts[src][name], 'logical_name': new, 'path': str(b)})
            ev.append(e)
    ev = sources[0][1] + ev + sources[-1][3]
    for i, e in enumerate(ev):
        e['sequence'] = i + 1
    gaps = [abs(b - a) for a, b in zip(foci, foci[1:])]
    m['focus_positions'] = foci
    m['plan'].update(start=foci[0], end=foci[-1], step=max(set(gaps), key=gaps.count))
    h = m['plan'].get('highlight')
    if h and ladder:
        # The engine gives a plane without a rung the nearest plane's, only within `every` planes. Joined passes put their
        # rungs side by side (three planes with, three without), so `every` must reach over the longest gap.
        h.update(every=1 + max(min(abs(j - q) for q in ladder) for j in range(len(foci))), first_plane=1, last_plane=len(foci))
    m['planned_planes'], m['join_note'] = len(foci), note
    m['planned_raws'] = len(foci) * m['pixel_shift_shots']
    dump = lambda name, rows: (out / name).write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8',  # noqa: E731
                                                      newline='\n')
    (out / 'manifest.json').write_text(json.dumps(m, indent=2), encoding='utf-8')
    dump('events.jsonl', ev)
    dump('transfer-receipts.jsonl', rec)
    shutil.copy2(sources[0][2][0][1] / 'result.json', out / 'result.json')
    print(out.name, 'planes', len(foci), 'foci', foci[0], foci[-1], 'gaps', sorted(set(gaps)), 'frames', frame, 'rung planes',
          len(ladder))


if __name__ == '__main__':
    op, a = sys.argv[1], [x for x in sys.argv[2:] if x != '--link']
    if op == 'split':
        src = Path(a[0])
        for out, keep in ((a[1], (0, 1)), (a[2], (2, 3))):
            write(Path(out), [load(src, lambda o: o % 4 in keep)], False, 'half of ' + src.name)
    elif op == 'thin':
        write(Path(a[0]), [load(Path(a[1]), lambda o: o % int(a[2]) == 0)], False, 'every %s. plane of %s' % (a[2], Path(a[1]).name))
    elif op == 'base':
        m, head, planes, tail = load(Path(a[1]))
        planes = [(f, s, [(e, n) for e, n in ev if e['event'] in ('focus_intent', 'focus_complete') or
                          (e['event'] == 'capture_buffered' and e['data'].get('tier') != 'highlight')]) for f, s, ev in planes]
        m['plan'].pop('highlight', None)
        write(Path(a[0]), [(m, head, planes, tail)], '--link' in sys.argv, 'base groups only of ' + Path(a[1]).name)
    else:
        write(Path(a[0]), [load(Path(s)) for s in a[1:]], '--link' in sys.argv, 'joined from ' + ', '.join(Path(s).name for s in a[1:]))
