"""Lane restore-gear, round 3, design item 8: every kept capture with the scarab stacks' gear near their focus.

  python gear_census.py > results/round3/gear-census.txt

Reads only each capture folder's manifest.json (read only): the camera model, the lens name and the f-number the
camera reported at the start (initial_status.properties), the planned focus positions (median, span) and the
number of planes. Folders: D:/StrehlCaptures (and one level of subfolders), C:/strehl-scratch/frontier/caps,
C:/strehl-scratch/impl/rig/caps and its day2. Listed: every capture at f/8 with the scarab stacks' lens whose
median focus lies within 3 400 units of 56 360.
"""
import json
import pathlib
import statistics

ROOTS = ['D:/StrehlCaptures', 'C:/strehl-scratch/frontier/caps', 'C:/strehl-scratch/impl/rig/caps',
         'C:/strehl-scratch/impl/rig/caps/day2']
FOCUS, WINDOW = 56360, 3400


def manifests():
    for r in ROOTS:
        root = pathlib.Path(r)
        if not root.exists():
            continue
        for m in list(root.glob('*/manifest.json')) + list(root.glob('*/*/manifest.json')):
            yield m


rows = {}
for m in manifests():
    try:
        v = json.loads(m.read_text())
    except Exception:
        continue
    props = (v.get('initial_status') or {}).get('properties') or {}
    fp = v.get('focus_positions') or []
    if not fp:
        continue
    lens = (props.get('LensName') or {}).get('value')
    fno = (props.get('FNumber') or {}).get('value')
    model = (v.get('initial_status') or {}).get('model')
    med = statistics.median(fp)
    rows[str(m.parent).replace('\\', '/')] = (model, lens, fno, med, min(fp), max(fp), len(fp),
                                               v.get('started_unix_ms'))

print('captures with a manifest and focus positions: %d' % len(rows))
lenses = sorted({(r[0], r[1], r[2]) for r in rows.values()}, key=str)
print('gear seen (model, lens, f-number x100):', lenses)
print('-- f/8, the scarab stacks lens, median focus within %d of %d:' % (WINDOW, FOCUS))
ref_lens = rows.get('C:/strehl-scratch/impl/rig/caps/stack-1796952361956-8919', (None, None))[1]
print('reference lens name (B5):', ref_lens)
for k, r in sorted(rows.items(), key=lambda kv: kv[1][7] or 0):
    if r[2] == 800 and r[1] == ref_lens and abs(r[3] - FOCUS) <= WINDOW:
        print('%-70s focus %6.0f (%d..%d) planes %3d started %s' % (k, r[3], r[4], r[5], r[6], r[7]))
