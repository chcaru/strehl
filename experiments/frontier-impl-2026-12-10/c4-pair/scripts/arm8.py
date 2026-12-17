"""Lane c4-pair: build one arm (a window or a base-only cut) from a day-8 product capture, by hard links.

    python -I arm8.py <capture dir> <out dir> [first=P0] [last=P1] [keep=K] [groups=keep|none]

The day-8 captures are product plan captures (capture_kind plan, plan.highlight every 2 with react, plan.subject
outline). An arm keeps source planes P0..P1 (1-based, inclusive; default all), every K-th from P0 (keep=K, a coarser step), renumbered 1..n, each plane's groups
in the capture's own event order. groups=none drops every highlight group (base exposure only) and removes
plan.highlight from the manifest; groups=keep (default) keeps each kept plane's highlight groups (0.5 s and the
reactive one) and keeps plan.highlight as captured. The manifest keeps everything else (plan.subject included);
plan.start/end, focus_positions, planned_planes and planned_raws are rewritten. Only capture_buffered events are
written (lane step-pair's arm.py, itself the rig lane's n7_arm.py, does the same). RAWs are HARD-LINKED under new
ordinal names; nothing is written into the capture folder.
"""
import copy
import json
import os
import pathlib
import sys


def main(capture, out, *opts):
    o = dict(kv.split('=', 1) for kv in opts)
    first = int(o.get('first', 1))
    last = int(o.get('last', 10 ** 9))
    groups = o.get('groups', 'keep')
    assert groups in ('keep', 'none'), groups
    folder = pathlib.Path(capture)
    events = [json.loads(line) for line in open(folder / 'events.jsonl', encoding='utf-8')]
    buffered = [e for e in events if e['event'] == 'capture_buffered']
    planes = sorted({e['data']['ordinal'] + 1 for e in buffered})
    keep = int(o.get('keep', 1))
    kept = [p for p in planes if first <= p <= last and (p - first) % keep == 0]
    renum = {p: i + 1 for i, p in enumerate(kept)}
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=False)
    seq = 0
    new_events, receipts, base_targets, rung_planes = [], [], [], []
    for e in buffered:
        d0 = e['data']
        plane0 = d0['ordinal'] + 1
        if plane0 not in renum:
            continue
        tier = d0.get('tier', 'base')
        if tier != 'base' and groups == 'none':
            continue
        e = copy.deepcopy(e)
        d = e['data']
        plane = renum[plane0]
        d['ordinal'] = plane - 1
        if tier == 'base':
            base_targets.append(d['target'])
        else:
            rung_planes.append(plane)
        files = sorted(d['response']['files'], key=lambda f: f['member_index'])
        for f in files:
            seq += 1
            new = 'frame-%06d.ARW' % seq
            src = folder / (f['name'] + '.straw')
            assert src.is_file(), src
            assert f.get('plane') == plane0, (f.get('plane'), plane0)
            os.link(src, out / (new + '.straw'))
            f['name'] = new
            f['plane'] = plane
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
    m['plan']['start'] = base_targets[0]
    m['plan']['end'] = base_targets[-1]
    if groups == 'none':
        m['plan'].pop('highlight', None)
    else:
        assert not rung_planes or rung_planes[0] == 1, rung_planes
    m['focus_positions'] = base_targets
    m['planned_planes'] = len(base_targets)
    m['planned_raws'] = seq
    (out / 'manifest.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8')
    rec = dict(capture=folder.name, first=first, last=last, keep=keep, groups=groups, planes=len(base_targets),
               first_focus=base_targets[0], last_focus=base_targets[-1], step=step, raws=seq,
               rung_planes=sorted(set(rung_planes)), source_planes=kept)
    (out.parent / (out.name + '.arm.json')).write_text(json.dumps(rec) + '\n')
    print(json.dumps(rec))


if __name__ == '__main__':
    main(*sys.argv[1:])
