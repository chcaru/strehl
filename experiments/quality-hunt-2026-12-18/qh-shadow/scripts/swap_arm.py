"""Lane qh-shadow, test 2: an arm whose one plane's base group is swapped for a repeat-set group at the same focus.

    python -I swap_arm.py <arm dir (from arm.py)> <out dir> <plane in the arm, 1-based> <repeat capture> <group, 1-based>

Every file of the arm is hard-linked under its own name, except the four members of the given plane, which are
replaced by the four members of the repeat set's group (same focus position, 60 680), linked under the replaced
frames' names; their journal entries take the group's sha256, group id and camera reply. The manifest is the
arm's. Nothing is written into either capture. The pair (arm, swapped arm) differs only by that group, so the
masters' difference is the fold's weight on that plane times the two groups' difference (test 2).
"""
import copy
import json
import os
import pathlib
import shutil
import sys

arm, out, plane, rep, group = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5])
arm, out, rep = pathlib.Path(arm), pathlib.Path(out), pathlib.Path(rep)
ev = [json.loads(line) for line in open(arm / 'events.jsonl', encoding='utf-8')]
rev = [json.loads(line) for line in open(rep / 'events.jsonl', encoding='utf-8')]
rb = [e for e in rev if e['event'] == 'capture_buffered']
src = rb[group - 1]
assert src['data']['target'] == 60680, src['data']['target']
out.mkdir(parents=True, exist_ok=False)
new_ev = []
swapped = 0
for e in ev:
    d = e['data']
    if e['event'] == 'capture_buffered' and d['ordinal'] + 1 == plane and d.get('tier', 'base') == 'base':
        assert d['target'] == 60680, d['target']
        e2 = copy.deepcopy(e)
        names = {f['member_index']: f['name'] for f in d['response']['files']}
        sfiles = sorted(src['data']['response']['files'], key=lambda f: f['member_index'])
        nf = []
        for f in sfiles:
            g = copy.deepcopy(f)
            g['name'] = names[f['member_index']]
            g['plane'] = plane
            os.link(rep / (f['name'] + '.straw'), out / (g['name'] + '.straw'))
            nf.append(g)
            swapped += 1
        e2['data']['response'] = copy.deepcopy(src['data']['response'])
        e2['data']['response']['files'] = nf
        e2['data']['exposure'] = src['data']['exposure']
        new_ev.append(e2)
        continue
    if e['event'] == 'capture_buffered':
        for f in d['response']['files']:
            os.link(arm / (f['name'] + '.straw'), out / (f['name'] + '.straw'))
    new_ev.append(e)
assert swapped == 4, swapped
with open(out / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
    for e in new_ev:
        fh.write(json.dumps(e) + '\n')
rec = []
for e in new_ev:
    if e['event'] == 'capture_buffered':
        for f in e['data']['response']['files']:
            rec.append({'durable': True, 'ok': True, 'logical_name': f['name'], 'sha256': f['sha256']})
with open(out / 'transfer-receipts.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
    for r in rec:
        fh.write(json.dumps(r) + '\n')
shutil.copyfile(arm / 'manifest.json', out / 'manifest.json')
print(json.dumps(dict(arm=str(arm), plane=plane, repeat=str(rep), group=group, files=len(rec))))
