"""Lane qh-shadow (qh-compute's arm.py, from step0-analysis; adds planes= and one-plane arms): build one arm (a window, a half-stack or a base-only cut) of a product capture.

    python -I arm.py <capture dir> <out dir> [first=P0] [last=P1] [keep=K] [groups=keep|none] [mode=link|copy]

Lane c4-pair's arm8.py (itself lane step-pair's arm.py and the rig lane's n7_arm.py) with one addition: mode=copy
copies the RAWs instead of hard-linking them, for sources on another volume (the owner's library on D:, read only).
An arm keeps source planes P0..P1 (1-based, inclusive; default all), every K-th from P0 (keep=K; keep=2 with first=1
or first=2 gives the odd or the even half-stack), renumbered 1..n, each plane's groups in the capture's own event order
(a plane retaken keeps every group, as the capture holds them, so the engine chooses as it does for the product).
groups=none drops every highlight group (base exposure only) and removes plan.highlight from the manifest. The
manifest keeps everything else; plan.start/end, focus_positions, planned_planes and planned_raws are rewritten. Only
capture_buffered events are written. Nothing is written into the capture folder.
"""
import copy
import json
import os
import pathlib
import shutil
import sys


def main(capture, out, *opts):
    o = dict(kv.split('=', 1) for kv in opts)
    first = int(o.get('first', 1))
    last = int(o.get('last', 10 ** 9))
    groups = o.get('groups', 'keep')
    mode = o.get('mode', 'link')
    assert groups in ('keep', 'none'), groups
    assert mode in ('link', 'copy'), mode
    folder = pathlib.Path(capture)
    events = [json.loads(line) for line in open(folder / 'events.jsonl', encoding='utf-8')]
    buffered = [e for e in events if e['event'] == 'capture_buffered']
    planes = sorted({e['data']['ordinal'] + 1 for e in buffered})
    keep = int(o.get('keep', 1))
    kept = [p for p in planes if first <= p <= last and (p - first) % keep == 0]
    if 'planes' in o:  # an explicit list of source planes (1-based), e.g. planes=1,2,3,11
        want = [int(t) for t in o['planes'].split(',')]
        kept = [p for p in planes if p in want]
        assert len(kept) == len(want), (kept, want)
    renum = {p: i + 1 for i, p in enumerate(kept)}
    # one target per kept plane (a retaken plane's groups may come later in the journal); every step equal except
    # possibly the last (a plan's end is clamped to its End mark): checked BEFORE anything is linked or copied
    pre = {}
    for e in buffered:
        if e['data']['ordinal'] + 1 in renum and e['data'].get('tier', 'base') == 'base':
            pre[renum[e['data']['ordinal'] + 1]] = e['data']['target']
    pt = [pre[p] for p in sorted(pre)]
    st = [b - a for a, b in zip(pt, pt[1:])]
    assert len(set(st[:-1])) <= 1 and (not st or abs(st[-1]) <= abs(st[0])), (set(st), pt)
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=False)
    seq = 0
    new_events, receipts, rung_planes = [], [], []
    target_of = {}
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
            # a retaken plane's groups may come later in the journal: one target per plane, in plane order
            target_of[plane] = d['target']
        else:
            rung_planes.append(plane)
        files = sorted(d['response']['files'], key=lambda f: f['member_index'])
        for f in files:
            seq += 1
            new = 'frame-%06d.ARW' % seq
            src = folder / (f['name'] + '.straw')
            assert src.is_file(), src
            assert f.get('plane') == plane0, (f.get('plane'), plane0)
            if mode == 'link':
                os.link(src, out / (new + '.straw'))
            else:
                shutil.copyfile(src, out / (new + '.straw'))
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
    base_targets = [target_of[p] for p in sorted(target_of)]
    assert base_targets == pt
    step = st[0] if st else 0
    m['plan']['start'] = base_targets[0]
    m['plan']['end'] = base_targets[-1]
    if 'step' in m['plan']:
        m['plan']['step'] = abs(step)
    if groups == 'none':
        m['plan'].pop('highlight', None)
    else:
        assert not rung_planes or rung_planes[0] == 1, rung_planes
    m['focus_positions'] = base_targets
    m['planned_planes'] = len(base_targets)
    m['planned_raws'] = seq
    (out / 'manifest.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8')
    rec = dict(capture=str(folder), first=first, last=last, keep=keep, groups=groups, mode=mode,
               planes=len(base_targets), first_focus=base_targets[0], last_focus=base_targets[-1], step=step,
               raws=seq, rung_planes=sorted(set(rung_planes)), source_planes=kept)
    (out.parent / (out.name + '.arm.json')).write_text(json.dumps(rec) + '\n')
    print(json.dumps(rec)[:600])


if __name__ == '__main__':
    main(*sys.argv[1:])
