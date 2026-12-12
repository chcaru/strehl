"""Review of lane frame-blur: an input folder that stands for a retake. Each plane's group comes from one of two
captures of the same subject, plan and exposure (night 3's n2 and n4, both 3.2 s, the same 32 focus positions).

  python build_swap.py <base capture> <other capture> <choice.json> <out folder>

`choice.json`: {"other": [ordinal, ...]}: the planes whose group is taken from the other capture; every other plane
keeps the base capture's group. No engine change.

The out folder holds hard links to the captures' RAW archives and the base capture's records (the captures are only
read; their listings are compared before and after). In the base journal:
- superseded groups (a plane's groups other than its last complete group) are removed, in both captures, as the lane's
  prep_drop.py does;
- for a plane taken from the other capture, the base's `capture_buffered` / `capture_complete` event of that plane is
  replaced by the other capture's event for its used group, with each file renamed `frame-5NNNNN.ARW` (the archive's
  restored name follows its file name; every other field, the SHA-256 included, is the other capture's own), and the
  other capture's durable transfer receipts for those files are appended under the new names.
Every whole group is a real four-shot group taken on the stand, so no member is rebuilt and the noise does not change.
"""
import copy
import json
import os
import pathlib
import shutil
import sys

base, other, spec, dst = (pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), json.loads(pathlib.Path(sys.argv[3])
                          .read_text()), pathlib.Path(sys.argv[4]))
take = {int(o) for o in spec.get('other', [])}


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir())]


def journal(folder):
    ev = [json.loads(l) for l in open(folder / 'events.jsonl', encoding='utf-8') if l.strip()]
    groups = {}
    for e in ev:
        if e['event'] not in ('capture_buffered', 'capture_complete'):
            continue
        files = e['data']['response'].get('files') or []
        for f in files:
            groups.setdefault(e['data']['ordinal'], {}).setdefault(f.get('group_id', ''), []).append(f)
    used = {}
    for o, gs in groups.items():
        complete = [g for g, fs in gs.items() if fs and len(fs) == fs[0].get('members', 1)]
        used[o] = complete[-1] if complete else list(gs)[-1]
    return ev, used


lb, lo = listing(base), listing(other)
ev_b, used_b = journal(base)
ev_o, used_o = journal(other)
other_event = {}
for e in ev_o:
    if e['event'] in ('capture_buffered', 'capture_complete'):
        files = e['data']['response'].get('files') or []
        o = e['data']['ordinal']
        if files and files[0].get('group_id', '') == used_o[o]:
            other_event[o] = e
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir(parents=True)
keep, links, superseded, swapped = [], [], 0, []
for e in ev_b:
    if e['event'] in ('capture_buffered', 'capture_complete'):
        d = e['data']
        files = d['response'].get('files') or []
        o = d['ordinal']
        if files and files[0].get('group_id', '') != used_b[o]:
            superseded += 1
            continue
        if o in take:
            e2 = copy.deepcopy(other_event[o])
            assert e2['data']['tier'] == d['tier'] and e2['data']['exposure'] == d['exposure'], o
            for f in e2['data']['response']['files']:
                new = 'frame-5' + f['name'][len('frame-0'):]
                links.append((other / (f['name'] + '.straw'), dst / (new + '.straw')))
                f['name'] = new
            e2['sequence'] = e['sequence']
            e2['unix_ms'] = e['unix_ms']
            keep.append(e2)
            swapped.append(o)
            continue
        for f in files:
            links.append((base / (f['name'] + '.straw'), dst / (f['name'] + '.straw')))
    keep.append(e)
with open(dst / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for e in keep:
        f.write(json.dumps(e, separators=(',', ':')) + '\n')
for p in base.iterdir():
    if p.is_file() and not p.name.endswith('.straw') and p.name != 'events.jsonl':
        shutil.copy2(p, dst / p.name)
# the other capture's durable receipts for the renamed files, under their new logical names (the engine binds a
# recorded file to a durable receipt by logical name and SHA-256)
rec_o = {}
for l in open(other / 'transfer-receipts.jsonl', encoding='utf-8'):
    if l.strip():
        r = json.loads(l)
        rec_o[r.get('logical_name')] = r
added = 0
with open(dst / 'transfer-receipts.jsonl', 'a', encoding='utf-8', newline='\n') as f:
    for s, t in links:
        if s.parent == other:
            r = dict(rec_o[s.name[:-len('.straw')]])
            r['logical_name'] = t.name[:-len('.straw')]
            f.write(json.dumps(r, separators=(',', ':')) + '\n')
            added += 1
for s, t in links:
    os.link(s, t)
print(json.dumps(dict(out=str(dst), linked=len(links), receipts_added=added, swapped=sorted(swapped), superseded_removed=superseded,
                      base_unchanged=listing(base) == lb, other_unchanged=listing(other) == lo)))
