"""Review step-pair: build one plan-form arm from a night-7 survey run (lane step-pair's arm.py, one option added).

    python -I arm.py <groups-manifest.tsv> <arm> <out dir> [keep=K] [groups=G] [first=P0] [last=P1]

As the lane's arm.py (itself the rig lane's n7_arm.py), unchanged in how an arm is written:
- first=P0, last=P1 (new) keep only source planes P0..P1 of the run (a window), before keep=K is applied;
- keep=K keeps source planes P0, P0+K, ... and renumbers them 1..n; a highlight group goes with its kept plane;
- groups=G keeps a highlight group only on arm planes 1, 1+G, ....
Each kept group's four archived RAWs are HARD-LINKED (no copy, nothing written into the capture folder) into the out
dir under new ordinal names in the product's order (a plane's base group, then its highlight group).
"""
import copy
import csv
import json
import os
import pathlib
import sys


def main(tsv, arm, out, *opts):
    o = dict(kv.split('=', 1) for kv in opts)
    keep = int(o.get('keep', 1))
    gevery = int(o.get('groups', 1))
    first = int(o.get('first', 1))
    last = int(o.get('last', 10 ** 9))
    rows = [r for r in csv.DictReader(open(tsv, encoding='utf-8'), delimiter='\t') if r['arm'] == arm]
    assert rows, arm
    folder = pathlib.Path(rows[0]['folder'])
    by_group = {int(r['group']): r for r in rows}
    events = []
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] == 'capture_buffered':
            events.append(e)
    assert len(events) == len(rows), (len(events), len(rows))
    groups = []
    for e in events:
        r = by_group[e['data']['ordinal']]
        assert int(r['focus']) == e['data']['target'], (r, e['data']['target'])
        assert e['data']['exposure']['shutter'] == int(r['exposure_code']), (r, e['data']['exposure'])
        groups.append((int(r['plane']), 0 if r['role'] == 'base' else 1, e))
    groups.sort(key=lambda g: (g[0], g[1]))
    kept_planes = sorted({p for p, _, _ in groups if first <= p <= last and (p - first) % keep == 0})
    renum = {p: i + 1 for i, p in enumerate(kept_planes)}
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=False)
    new_events, receipts = [], []
    seq = 0
    rung_planes, rung_codes, base_targets = [], set(), []
    for plane0, rung, e in groups:
        if plane0 not in renum:
            continue
        plane = renum[plane0]
        if rung and (plane - 1) % gevery != 0:
            continue
        e = copy.deepcopy(e)
        d = e['data']
        d['ordinal'] = plane - 1
        if rung:
            d['tier'] = 'highlight'
            rung_planes.append(plane)
            rung_codes.add(d['exposure']['shutter'])
        else:
            base_targets.append(d['target'])
        files = sorted(d['response']['files'], key=lambda f: f['member_index'])
        for f in files:
            seq += 1
            new = 'frame-%06d.ARW' % seq
            src = folder / (f['name'] + '.straw')
            assert src.is_file(), src
            os.link(src, out / (new + '.straw'))
            f['name'] = new
            f['plane'] = plane
            if rung:
                f['tier'] = 'highlight'
            receipts.append({'durable': True, 'ok': True, 'logical_name': new, 'sha256': f['sha256']})
        d['response']['files'] = files
        new_events.append(e)
    with open(out / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for e in new_events:
            fh.write(json.dumps(e) + '\n')
    with open(out / 'transfer-receipts.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for r in receipts:
            fh.write(json.dumps(r) + '\n')
    m = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    step = base_targets[1] - base_targets[0]
    assert all(b - a == step for a, b in zip(base_targets, base_targets[1:])), base_targets
    m['capture_kind'] = 'plan'
    m['plan'] = {'approach': m['plan'].get('approach', 128), 'capture_timeout_s': m['plan'].get('capture_timeout_s', 120),
                 'end': base_targets[-1], 'settle_ms': m['plan'].get('settle_ms', 500), 'start': base_targets[0],
                 'step': step}
    if rung_planes:
        assert len(rung_codes) == 1, rung_codes
        gaps = {b - a for a, b in zip(rung_planes, rung_planes[1:])}
        every = gaps.pop() if len(gaps) == 1 else 1
        assert not gaps and rung_planes[0] == 1, rung_planes
        m['plan']['highlight'] = {'every': every, 'first_plane': 1, 'last_plane': 4294967295, 'shots': 4,
                                  'shutter': rung_codes.pop()}
    m['focus_positions'] = base_targets
    m['planned_planes'] = len(base_targets)
    m['planned_raws'] = seq
    (out / 'manifest.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8')
    rec = dict(arm=arm, folder=folder.name, keep=keep, groups=gevery, first=first, last=last,
               planes=len(base_targets), first_focus=base_targets[0], last_focus=base_targets[-1], step=step,
               rung_planes=rung_planes, highlight=m['plan'].get('highlight'), raws=seq, source_planes=kept_planes)
    (out.parent / (out.name + '.arm.json')).write_text(json.dumps(rec) + '\n')
    print(json.dumps({k: rec[k] for k in ('arm', 'keep', 'groups', 'first', 'last', 'planes', 'first_focus',
                                          'last_focus', 'step', 'raws')}), 'highlight', rec['highlight'])


if __name__ == '__main__':
    main(*sys.argv[1:])
