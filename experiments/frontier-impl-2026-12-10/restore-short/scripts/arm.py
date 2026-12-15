"""Lane restore-short (from lane expose-long n5_arm.py, links replaced by copies): build one night-5 arm as a product-form capture folder in scratch, from a survey-kind run.

  python -I n5_arm.py <groups-manifest.tsv> <arm> <out dir>

The night-5 arms were shot as survey-kind runs: every group, base or rung, is its own "plane" there. The groups
manifest (rig-night5.md, `rig-night/results/night5/groups-manifest.tsv`) says which group is a base and which a rung
and at which plane. This writes what the product writes for a plan with highlight groups (as the product-path D1
`stack-1797247677323-52011` holds them):
- each group's four archived RAWs COPIED (no links) into <out dir> under new ordinal names frame-NNNNNN.ARW.straw, in the
  product's order (a plane's base group, then its rung); nothing is written into the capture folder;
- events.jsonl: the capture_buffered events, verbatim except: a base group's ordinal = its plane - 1 and its
  files' plane = its plane; a rung's ordinal and files' plane = its base's, its `tier` (event and files)
  "highlight";
- transfer-receipts.jsonl binding each new name to its file's recorded sha256;
- manifest.json: the run's own, capture_kind "plan", plan {start, end, step} of the base planes and, with rungs,
  plan.highlight {shutter (the rungs' camera value), every (from the rung planes), first_plane 1, last_plane
  4294967295, shots 4}, focus_positions of the base planes.
Each group is matched to its manifest row by run order (the event's ordinal) and checked against the row's
focus and exposure.
"""
import copy
import csv
import json
import shutil
import pathlib
import sys


def code_seconds(c):
    n, d = c >> 16, c & 0xFFFF
    return n / d if d else None


def main(tsv, arm, out, lo=None, hi=None, k=None):
    """Lane restore-short: with lo, hi, k only the base planes lo..hi with (plane - lo) % k == 0 (and their rungs) are
    kept, renumbered from 1 in order."""
    rows = [r for r in csv.DictReader(open(tsv, encoding='utf-8'), delimiter='\t') if r['arm'] == arm]
    if lo is not None:
        lo, hi, k = int(lo), int(hi), int(k)
        keep = sorted({int(r['plane']) for r in rows if lo <= int(r['plane']) <= hi and (int(r['plane']) - lo) % k == 0})
        renum = {p: i + 1 for i, p in enumerate(keep)}
    else:
        renum = None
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
        t = code_seconds(e['data']['exposure']['shutter'])
        assert int(r['focus']) == e['data']['target'], (r, e['data']['target'])
        assert abs(t - float(r['exposure_s'])) < 0.01, (r, t)
        plane = int(r['plane'])
        if renum is not None:
            if plane not in renum:
                continue
            plane = renum[plane]
        groups.append((plane, 0 if r['role'] == 'base' else 1, e))
    groups.sort(key=lambda g: (g[0], g[1]))
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=False)
    new_events, receipts = [], []
    seq = 0
    rung_planes, rung_codes, base_targets = [], set(), []
    for plane, rung, e in groups:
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
            shutil.copyfile(src, out / (new + ".straw"))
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
    print(arm, folder.name, 'planes', len(base_targets), base_targets[0], '..', base_targets[-1], 'step', step,
          'rungs on', rung_planes, 'highlight', m['plan'].get('highlight'))


if __name__ == '__main__':
    main(*sys.argv[1:7])
