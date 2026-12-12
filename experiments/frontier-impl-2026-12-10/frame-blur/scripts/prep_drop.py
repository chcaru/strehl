"""Lane frame-blur: an input folder for a render with chosen members or planes left out. No engine change.

  python prep_drop.py <capture folder> <out folder> <drop.json>

`drop.json`: {"members": [[ordinal, group_id, member_index], ...], "planes": [ordinal, ...]}.

The out folder holds hard links to the capture's RAW archives and copies of its records (the capture is only read;
its listing is compared before and after by render.py on the out folder and by this script on the capture). Then:

- Superseded groups (a plane's groups other than the one the stack uses: its last complete group) are removed from
  `events.jsonl`, so that a member left out of the used group cannot make the engine fall back to the superseded group.
  The identity arm (nothing left out) shows that this alone changes no byte of the master.
- A member left out: its archive is not linked. Its group is then incomplete, and the default assembly switch
  (`STREHL_PIXEL_SHIFT_ASSEMBLY=refused`, N11) rebuilds it from its remaining durable members, placed where they
  were measured (crates/strehl-cli/src/measured-assembly.rs). This is the product's own path for a group with a
  missing member.
- A plane left out: its events (focus_intent, focus_complete, capture_intent, capture_buffered,
  error_correction_off, error_correction_retake and any event carrying its ordinal) are removed, its archives are not
  linked, and the manifest's focus_positions drops its position (as hold-picture's prep.py halves).
"""
import json
import os
import pathlib
import shutil
import sys

src, dst, spec = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), json.loads(pathlib.Path(sys.argv[3]).read_text())
drop_members = {(int(o), g, int(m)) for o, g, m in spec.get('members', [])}
drop_planes = {int(o) for o in spec.get('planes', [])}


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir())]


before = listing(src)
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir(parents=True)
ev = [json.loads(l) for l in open(src / 'events.jsonl', encoding='utf-8') if l.strip()]

# groups per plane in journal order, with completeness as the engine judges it (all members present by binding)
groups = {}
for e in ev:
    if e['event'] not in ('capture_buffered', 'capture_complete'):
        continue
    files = e['data']['response'].get('files') or []
    for f in files:
        key = (f['plane'], f.get('group_id', ''))
        groups.setdefault(f['plane'], {}).setdefault(key[1], []).append(f)
used = {}
for plane, gs in groups.items():
    complete = [g for g, fs in gs.items() if fs and len(fs) == fs[0].get('members', 1)]
    used[plane] = complete[-1] if complete else list(gs)[-1]

keep, linked, dropped, superseded = [], [], [], 0
for e in ev:
    d = e.get('data') if isinstance(e.get('data'), dict) else {}
    o = d.get('ordinal')
    if o is not None and int(o) in drop_planes:
        continue
    if e['event'] in ('capture_buffered', 'capture_complete'):
        files = d['response'].get('files') or []
        plane = files[0]['plane'] if files else None
        if plane is not None and files[0].get('group_id', '') != used[plane]:
            superseded += 1
            continue
        for f in files:
            k = (int(o), f.get('group_id', ''), int(f.get('member_index', 1)))
            if k in drop_members:
                dropped.append(f['name'])
            else:
                linked.append(f['name'])
    keep.append(e)
with open(dst / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for e in keep:
        f.write(json.dumps(e, separators=(',', ':')) + '\n')
for p in src.iterdir():
    if p.name.endswith('.straw') or p.name == 'events.jsonl':
        continue
    if p.is_file():
        shutil.copy2(p, dst / p.name)
if drop_planes:
    man = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    if isinstance(man.get('focus_positions'), list):
        man['focus_positions'] = [p for i, p in enumerate(man['focus_positions']) if i not in drop_planes]
    (dst / 'manifest.json').write_text(json.dumps(man, indent=2), encoding='utf-8')
for n in linked:
    os.link(src / (n + '.straw'), dst / (n + '.straw'))
after = listing(src)
print(json.dumps(dict(out=str(dst), linked=len(linked), dropped=dropped, planes_dropped=sorted(drop_planes),
                      superseded_events_removed=superseded, capture_unchanged=before == after)))
