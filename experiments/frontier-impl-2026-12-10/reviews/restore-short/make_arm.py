"""Lane step-thin: build one arm of an owner's capture as a product-form capture folder in scratch, by COPYING the
selected groups' archived RAWs (no links of any kind; the capture folder is only read).

  python -I make_arm.py <capture dir> <out dir> <lo> <hi> <k> <phase> <rungs>
  python -I make_arm.py <capture dir> - <lo> <hi> <k> <phase> <rungs> <floor GB> <extra GB>
      dry run: copy nothing; exit 3 if C: free minus the arm's bytes minus <extra GB> would fall under <floor GB>

Planes are the capture's own 1-based plane numbers. The arm keeps planes lo..hi whose offset (plane - lo) % k ==
phase. <rungs>:
- every2: a kept plane keeps its highlight groups only if the arm plane before it did not keep any (the first kept
  plane that has them keeps them). For the whole slab (k 1) and odd k this is the capture's own pattern; for even k
  starting on a rung plane it drops every second arm plane's rungs, so that every arm carries highlight groups on
  every second plane, as the planner would have placed them for a capture at the arm's step.
- none: no highlight groups.
For each kept plane every recorded group of the kept tiers is copied in recording order (retakes included, so the
engine's own choice, the last complete group of a plane, is unchanged); files are renamed frame-NNNNNN.ARW.straw in
that order. events.jsonl holds those groups' capture_buffered / capture_complete events, verbatim except each file's
name and plane (the arm's 1-based plane) and the event's ordinal (plane - 1). transfer-receipts.jsonl binds each new
name to its recorded SHA-256. manifest.json is the capture's own with plan.start / end / step, focus_positions,
planned_planes and planned_raws of the arm; plan.highlight kept with every 2 (removed for 'none').
Writes selection.json (planes, targets, sources, bytes). Prints the bytes copied.
"""
import copy
import json
import pathlib
import shutil
import sys


def main(cap, out, lo, hi, k, phase, rungs, floor=None, extra=None):
    dry = out == '-'
    cap, out = pathlib.Path(cap), pathlib.Path(out)
    lo, hi, k, phase = int(lo), int(hi), int(k), int(phase)
    # review addition: 'all' keeps every kept plane's highlight groups (rungs on every arm plane)
    assert rungs in ('every2', 'none', 'all'), rungs
    ev = [json.loads(l) for l in open(cap / 'events.jsonl', encoding='utf-8')]
    groups = []  # (plane, tier, event)
    for e in ev:
        if e['event'] not in ('capture_buffered', 'capture_complete'):
            continue
        files = e['data']['response']['files']
        planes = {f['plane'] for f in files}
        assert len(planes) == 1, planes
        tiers = {f.get('tier', e['data'].get('tier', 'base')) for f in files}
        assert len(tiers) == 1, tiers
        groups.append((planes.pop(), tiers.pop(), e))
    all_planes = sorted({g[0] for g in groups})
    keep = [p for p in all_planes if lo <= p <= hi and (p - lo) % k == phase]
    has_rungs = {p for p, t, _ in groups if t != 'base'}
    rung_keep = set()
    prev = False
    for p in keep:
        if rungs == 'all' and p in has_rungs:
            rung_keep.add(p)
        elif rungs == 'every2' and p in has_rungs and not prev:
            rung_keep.add(p)
            prev = True
        else:
            prev = False
    arm_plane = {p: i + 1 for i, p in enumerate(keep)}
    if dry:
        need = 0
        for p, t, e in groups:
            if p in arm_plane and (t == 'base' or p in rung_keep):
                need += sum((cap / (f['name'] + '.straw')).stat().st_size for f in e['data']['response']['files'])
        gib = 2.0 ** 30  # GB as PowerShell reports them
        free = shutil.disk_usage('C:/').free / gib
        left = free - need / gib - float(extra)
        print('dry: arm %.2f GB, C: free %.2f GB, after arm and %.1f GB of outputs %.2f GB (floor %s; GB = 2^30 B)' % (
            need / gib, free, float(extra), left, floor))
        # review of restore-short: the review's scratch budget (15 GB) caps one arm at 12.5 GB
        if need / gib > 12.5:
            print('dry: arm over the review\'s 12.5 GB cap; not built')
            sys.exit(3)
        sys.exit(3 if left < float(floor) else 0)
    out.mkdir(parents=True, exist_ok=False)
    new_events, receipts, rows = [], [], []
    seq = 0
    nbytes = 0
    targets = {}
    for p, t, e in groups:
        if p not in arm_plane or (t != 'base' and p not in rung_keep):
            continue
        e = copy.deepcopy(e)
        d = e['data']
        d['ordinal'] = arm_plane[p] - 1
        if t == 'base':
            targets.setdefault(arm_plane[p], d['target'])
        files = d['response']['files']
        srcs = []
        for f in files:
            seq += 1
            new = 'frame-%06d.ARW' % seq
            src = cap / (f['name'] + '.straw')
            assert src.is_file(), src
            shutil.copyfile(src, out / (new + '.straw'))
            nbytes += src.stat().st_size
            srcs.append(f['name'])
            f['name'] = new
            f['plane'] = arm_plane[p]
            receipts.append({'durable': True, 'ok': True, 'logical_name': new, 'sha256': f['sha256']})
        new_events.append(e)
        rows.append(dict(plane=p, arm_plane=arm_plane[p], tier=t, target=d['target'], group=files[0].get('group_id'),
                         sources=srcs))
    with open(out / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for e in new_events:
            fh.write(json.dumps(e) + '\n')
    with open(out / 'transfer-receipts.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for r in receipts:
            fh.write(json.dumps(r) + '\n')
    m = json.loads((cap / 'manifest.json').read_text(encoding='utf-8'))
    tg = [targets[i] for i in sorted(targets)]
    step = (tg[1] - tg[0]) if len(tg) > 1 else 0
    m['plan']['start'] = tg[0]
    m['plan']['end'] = tg[-1]
    m['plan']['step'] = step
    if rungs == 'none' or not rung_keep:
        m['plan'].pop('highlight', None)
    else:
        m['plan']['highlight']['every'] = 1 if rungs == 'all' else 2
    m['focus_positions'] = tg
    m['planned_planes'] = len(tg)
    m['planned_raws'] = seq
    (out / 'manifest.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8')
    sel = dict(capture=str(cap), lo=lo, hi=hi, k=k, phase=phase, rungs=rungs, planes=keep,
               rung_planes=sorted(rung_keep), targets=tg, files=seq, bytes=nbytes, groups=rows)
    (out / 'selection.json').write_text(json.dumps(sel, indent=1) + '\n')
    print('arm', out.name, 'planes', len(keep), keep[:6], '...', 'targets', tg[0], '..', tg[-1], 'step', step,
          'rung planes', len(rung_keep), 'files', seq, 'GB %.2f' % (nbytes / 1e9))


if __name__ == '__main__':
    main(*sys.argv[1:10])
