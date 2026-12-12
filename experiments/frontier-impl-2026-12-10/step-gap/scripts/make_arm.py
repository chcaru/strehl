"""Lane step-gap: build a capture folder in scratch that holds a plane selection of the dense stack.

  python -I make_arm.py <out dir> <step multiple k> <phase p>      planes i with i % k == p (i = 0..150, focus order)
  python -I make_arm.py <out dir> list <i,j,...>                   an explicit list of plane indices

The dense stack (D2-dense, 151 planes, 59524..60124 at step 4) is four consecutive survey runs in
C:/strehl-scratch/impl/rig/caps/day2 (read only). For the selected planes, in focus order:
- each group's four archived RAWs are HARD-LINKED into <out dir> under new ordinal names frame-NNNNNN.ARW.straw
  (filename order = focus order); nothing is written into a capture folder;
- events.jsonl holds the selected groups' capture_buffered events, verbatim except each file's name and plane
  (renumbered 1..n); sha256, group_id, member_index and members are kept;
- transfer-receipts.jsonl binds each new name to its file's recorded sha256 (durable, ok);
- manifest.json is run 1's with capture_kind "plan", plan {start, end, step} of the selection (no highlight plan:
  none was taken), focus_positions, planned_planes and planned_raws of the selection.
Writes selection.json (indices, focus positions, source files).
"""
import copy
import json
import os
import pathlib
import sys

DAY2 = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day2')
RUNS = ['stack-1797018102476-643', 'stack-1797018380337-643', 'stack-1797018658269-643', 'stack-1797018940501-643']


def groups():
    out = []
    for r in RUNS:
        for line in open(DAY2 / r / 'events.jsonl', encoding='utf-8'):
            e = json.loads(line)
            if e['event'] == 'capture_buffered':
                out.append((r, e))
    out.sort(key=lambda x: x[1]['data']['target'])
    assert len(out) == 151 and len({x[1]['data']['target'] for x in out}) == 151
    return out


def main(out, mode, arg):
    out = pathlib.Path(out)
    gs = groups()
    if mode == 'list':
        sel = sorted(int(v) for v in arg.split(','))
    else:
        k, p = int(mode), int(arg)
        sel = [i for i in range(len(gs)) if i % k == p]
    out.mkdir(parents=True, exist_ok=False)
    events, receipts, rows = [], [], []
    seq = 0
    for plane, i in enumerate(sel, 1):
        run, e = gs[i]
        e = copy.deepcopy(e)
        files = sorted(e['data']['response']['files'], key=lambda f: f['member_index'])
        src_names = []
        for f in files:
            seq += 1
            new = 'frame-%06d.ARW' % seq
            src = DAY2 / run / (f['name'] + '.straw')
            assert src.is_file(), src
            os.link(src, out / (new + '.straw'))
            src_names.append('%s/%s' % (run, f['name']))
            f['name'] = new
            f['plane'] = plane
            receipts.append({'durable': True, 'ok': True, 'logical_name': new, 'sha256': f['sha256']})
        e['data']['response']['files'] = files
        events.append(e)
        rows.append(dict(index=i, plane=plane, target=e['data']['target'], sources=src_names))
    with open(out / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for e in events:
            fh.write(json.dumps(e) + '\n')
    with open(out / 'transfer-receipts.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for r in receipts:
            fh.write(json.dumps(r) + '\n')
    m = json.loads((DAY2 / RUNS[0] / 'manifest.json').read_text(encoding='utf-8'))
    targets = [r['target'] for r in rows]
    step = (targets[1] - targets[0]) if len(targets) > 1 else 0
    m['capture_kind'] = 'plan'
    m['plan'] = {'approach': m['plan'].get('approach', 128), 'capture_timeout_s': m['plan'].get('capture_timeout_s', 120),
                 'end': targets[-1], 'settle_ms': m['plan'].get('settle_ms', 500), 'start': targets[0], 'step': step}
    m['focus_positions'] = targets
    m['planned_planes'] = len(targets)
    m['planned_raws'] = 4 * len(targets)
    (out / 'manifest.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8')
    (out / 'selection.json').write_text(json.dumps(dict(mode=mode, arg=arg, planes=rows), indent=1) + '\n')
    print(out.name, 'planes', len(sel), 'targets', targets[0], '..', targets[-1], 'step', step)


if __name__ == '__main__':
    main(*sys.argv[1:4])
