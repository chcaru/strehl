"""E1 arm A: an isolated copy of the E1 stack in which the 1/10 s group (T_cal) is the base and the
1/160 s group (T_short) its only highlight tier; the 0.4 s groups (T_hi) are left out.

  python make_arm_a.py <E1 stack> <out parent>

The capture is read only. Copied: the 1/10 s and 1/160 s RAW archives (bytes unchanged), the
receipts, result.json. Rewritten in the copy: events.jsonl (capture_buffered events of the 0.4 s
groups dropped; the 1/10 s events and their files relabelled tier "base"), manifest.json (the
run's initial ShutterSpeed = 1/10 s, plan.highlight.shutter = 1/160 s, no `shorter` rung).
"""
import json
import pathlib
import shutil
import sys

# Fix round 2 overexposed capture (2026-12-09 daytime): T_hi 1.6 s, T_cal 0.4 s, T_short 1/40 s; the
# docstring's E1 times read as these.
T_HI, T_CAL, T_SHORT = 1048586, 262154, 65576   # 1.6 s, 0.4 s, 1/40 s (Sony codes)

src, parent = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
dst = parent / src.name
dst.mkdir(parents=True, exist_ok=False)
lines, keep, dropped = [], set(), 0
for line in open(src / 'events.jsonl', encoding='utf-8'):
    e = json.loads(line)
    if e['event'] in ('capture_buffered', 'capture_complete'):
        sh = e['data']['exposure']['shutter']
        if sh == T_HI:
            dropped += 1
            continue
        if sh == T_CAL:
            e['data']['tier'] = 'base'
            for f in e['data']['response']['files']:
                f['tier'] = 'base'
        else:
            assert sh == T_SHORT and e['data']['tier'] == 'highlight', e['data']
        for f in e['data']['response']['files']:
            keep.add(f['name'])
        line = json.dumps(e) + '\n'
    lines.append(line)
(dst / 'events.jsonl').write_text(''.join(lines), encoding='utf-8')
m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
m['initial_status']['properties']['ShutterSpeed']['value'] = T_CAL
m['plan']['highlight']['shutter'] = T_SHORT
m['plan']['highlight'].pop('shorter', None)
m['e1m1_note'] = 'E1 arm A copy (fix-e1m1-2026-12-09): 1/10 s relabelled base, 1/160 s its tier, 0.4 s dropped'
(dst / 'manifest.json').write_text(json.dumps(m, indent=1), encoding='utf-8')
for n in ('transfer-receipts.jsonl', 'result.json'):
    shutil.copy2(src / n, dst / n)
for i, name in enumerate(sorted(keep)):
    shutil.copy2(src / (name + '.straw'), dst / (name + '.straw'))
print('dropped events', dropped, 'files copied', len(keep), dst)
