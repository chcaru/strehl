"""Lane step-thin: what a plane and a highlight group take in the owner's captures, from their journals (read only),
and the fixture the timing test is built from.

  python -I journal_cadence.py <out fixture.json> <capture dir> ...

Per capture: the total from the first focus_intent to the last capture_buffered; per plane, focus_intent to the
next focus_intent (the last plane to its last capture_buffered); planes split by how many highlight groups they
took (a retaken plane is left out of the split). What a group adds = mean(planes with k groups) minus mean(planes
with none), over k. Group time intent to buffered is reported beside. The fixture holds per capture: planes, the
base and highlight shutter codes, groups per rung plane, rung planes, shots, settle and the measured total.
"""
import collections
import json
import pathlib
import statistics
import sys


def sec(c):
    return (c >> 16) / (c & 0xFFFF)


out = []
for d in map(pathlib.Path, sys.argv[2:]):
    m = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
    ev = [json.loads(l) for l in open(d / 'events.jsonl', encoding='utf-8')]
    focus = [(e['unix_ms'], e['data']['ordinal']) for e in ev if e['event'] == 'focus_intent']
    bufs = [e for e in ev if e['event'] == 'capture_buffered']
    t0, t1 = focus[0][0], bufs[-1]['unix_ms']
    groups = collections.defaultdict(list)
    for e in bufs:
        groups[e['data']['ordinal']].append(e)
    retaken = {e['data']['ordinal'] for e in ev if e['event'] == 'retake_intent'}
    by_k = collections.defaultdict(list)
    starts = {o: t for t, o in focus}
    ords = sorted(starts)
    for i, o in enumerate(ords):
        end = starts[ords[i + 1]] if i + 1 < len(ords) else groups[o][-1]['unix_ms']
        if o in retaken:
            continue
        k = sum(1 for e in groups[o] if e['data'].get('tier', 'base') != 'base')
        by_k[k].append((end - starts[o]) / 1000)
    base = [e for e in bufs if e['data'].get('tier', 'base') == 'base']
    hl = [e for e in bufs if e['data'].get('tier', 'base') != 'base']
    intents = {}
    gdur = []
    for e in ev:
        if e['event'] == 'capture_intent':
            intents[(e['data']['ordinal'], e['data'].get('tier'), e['data'].get('exposure', {}).get('shutter'))] = e['unix_ms']
        if e['event'] == 'capture_buffered' and e['data'].get('tier', 'base') != 'base':
            k = (e['data']['ordinal'], e['data'].get('tier'), e['data']['exposure']['shutter'])
            gdur.append((e['unix_ms'] - intents[k]) / 1000)
    plan = m['plan']
    hcodes = sorted({e['data']['exposure']['shutter'] for e in hl}, key=lambda c: -sec(c))
    rung_planes = len({e['data']['ordinal'] for e in hl})
    mean0 = statistics.mean(by_k[0]) if by_k[0] else None
    adds = {k: (statistics.mean(v) - mean0) / k for k, v in by_k.items() if k and mean0}
    row = dict(capture=d.name, planes=m['planned_planes'], shots=m.get('pixel_shift_shots', 1),
               settle_ms=plan.get('settle_ms', 500), base_shutter=base[0]['data']['exposure']['shutter'],
               highlight_shutters=hcodes, rung_planes=rung_planes, total_s=(t1 - t0) / 1000,
               plane_without_s=mean0, group_adds_s=adds, group_intent_to_buffered_s=statistics.mean(gdur) if gdur else None,
               planes_by_groups={k: len(v) for k, v in by_k.items()})
    out.append(row)
    print(json.dumps(row))
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + '\n')
