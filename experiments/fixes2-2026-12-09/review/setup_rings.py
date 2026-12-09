import json
import pathlib

root = pathlib.Path('D:/StrehlCaptures')
ref = json.loads((root / 'stack-1795713444768-14989' / 'manifest.json').read_text())['plan']['subject']['rings']
same = other = 0
kinds = set()
for m in sorted((root / 'setup-page-2026-11-27').glob('*/manifest.json')):
    v = json.loads(m.read_text())
    s = (v.get('plan') or {}).get('subject')
    if not s:
        continue
    kinds.add(v.get('capture_kind'))
    if s['rings'] == ref:
        same += 1
    else:
        other += 1
print('setup-page outlines equal to the weevil stack-1795713444768 outline:', same, 'different:', other, 'kinds', kinds)
