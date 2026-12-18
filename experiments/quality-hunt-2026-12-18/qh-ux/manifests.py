"""qh-ux: the owner's captures' exposure and plan, read only from each manifest.json.

python -I manifests.py ROOT   prints TSV: folder, kind, planes, step, iso, shutter code, highlight shutter, start, end
"""
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
print('folder\tkind\tplanes\tstep\tiso\tshutter\thl_shutter\thl_every\tstart\tend\tshots')
for d in sorted(root.glob('stack-*')):
    m = d / 'manifest.json'
    if not m.exists():
        continue
    try:
        j = json.loads(m.read_text(encoding='utf-8'))
    except Exception:
        continue
    p = j.get('plan') or {}
    props = (j.get('initial_status') or {}).get('properties') or {}
    iso = (props.get('IsoSensitivity') or {}).get('value')
    sh = (props.get('ShutterSpeed') or {}).get('value')
    hl = p.get('highlight') or {}
    print('\t'.join(str(x) for x in [d.name, j.get('capture_kind'), j.get('planned_planes'), p.get('step'), iso,
                                     sh, hl.get('shutter'), hl.get('every'), p.get('start'), p.get('end'),
                                     j.get('pixel_shift_shots')]))
