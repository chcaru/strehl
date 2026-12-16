"""Review step-pair: a plan-form window arm from P (the product Start at step 12), as arm.py builds the survey arms.

    python -I armp.py <P capture folder> <out dir> first=P0 last=P1 [shutter=327690]

P's journal names each group's plane by its ordinal (plane - 1) and its tier (base or highlight), with three groups
a plane: base 5 s, highlight 0.5 s (327690) and the reactive 1/40 s (65576). This keeps planes P0..P1, each plane's
base group and its 0.5 s group only (the survey arms' rule: no 1/40 s ladder), hard-links the RAWs (nothing written
into the capture) and writes the manifest as arm.py does: capture_kind plan, plan.highlight every 1, no subject
outline, no ladder, no react.
"""
import copy
import json
import os
import pathlib
import sys


def main(folder, out, *opts):
    o = dict(kv.split('=', 1) for kv in opts)
    first, last = int(o['first']), int(o['last'])
    keep_shutter = int(o.get('shutter', 327690))
    folder = pathlib.Path(folder)
    groups = []
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        plane = d['ordinal'] + 1
        tier = d.get('tier', 'base')
        if not first <= plane <= last:
            continue
        if tier == 'highlight' and d['exposure']['shutter'] != keep_shutter:
            continue
        groups.append((plane, 0 if tier == 'base' else 1, e))
    groups.sort(key=lambda g: (g[0], g[1]))
    planes = sorted({p for p, _, _ in groups})
    renum = {p: i + 1 for i, p in enumerate(planes)}
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=False)
    new_events, receipts, base_targets, rung_planes, codes = [], [], [], [], set()
    seq = 0
    for plane0, rung, e in groups:
        plane = renum[plane0]
        e = copy.deepcopy(e)
        d = e['data']
        d['ordinal'] = plane - 1
        if rung:
            d['tier'] = 'highlight'
            rung_planes.append(plane)
            codes.add(d['exposure']['shutter'])
        else:
            d['tier'] = 'base'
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
            f['tier'] = 'highlight' if rung else 'base'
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
    assert len(codes) == 1 and rung_planes == list(range(1, len(base_targets) + 1)), (codes, rung_planes)
    m['plan']['highlight'] = {'every': 1, 'first_plane': 1, 'last_plane': 4294967295, 'shots': 4,
                              'shutter': codes.pop()}
    m['focus_positions'] = base_targets
    m['planned_planes'] = len(base_targets)
    m['planned_raws'] = seq
    (out / 'manifest.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8')
    rec = dict(arm='P', first=first, last=last, planes=len(base_targets), first_focus=base_targets[0],
               last_focus=base_targets[-1], step=step, raws=seq, manifest_keys=sorted(m))
    (out.parent / (out.name + '.arm.json')).write_text(json.dumps(rec) + '\n')
    print(json.dumps(rec))


if __name__ == '__main__':
    main(*sys.argv[1:])
