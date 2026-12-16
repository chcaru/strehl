"""Lane relief: Relief at 0 is candidate 14, byte for byte. Both builds of relief-exports (the base from
`git archive f80dbdd37`, whose crates equal candidate 14's, with the one `RELIEF` line removed; this branch with
strength 0) write every export format and range, the gain-map AVIF at full and Web size (STREHL_GAIN_MAP=on), the
owner's Web preset, and the Develop view's overview, native and stride-4 pixels, for each photograph; every file is
compared by SHA-256.

usage: python -I same.py BASE_EXE NEW_EXE OUT tag...

Round 2 (copied from round 1's script): RELIEF_SAME_NEW_STRENGTH sets the new build's strength (default 0), for
the control that the comparison sees a change (a small strength must make files differ).
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

base, new, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
tags = sys.argv[4:]
PH = Path(r'C:\strehl-scratch\impl\relief\photos')
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_') and not k.startswith('RELIEF_')}
env['STREHL_GAIN_MAP'] = 'on'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


report = {'base_exe': sha(base), 'new_exe': sha(new), 'photographs': {}}
strength = os.environ.get('RELIEF_SAME_NEW_STRENGTH', '0')
report['new_strength'] = strength
for tag in tags:
    res = {}
    for name, exe in (('base', base), ('new', new)):
        d = out / tag / name
        r = subprocess.run([str(exe), str(PH / tag / 'master.tiff'), str(PH / tag / 'result.strehl-edits.json'),
                            str(d), strength if name == 'new' else '0'], capture_output=True, text=True, env=env)
        res[name] = {'exit': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr[-400:],
                     'files': {p.name: sha(p) for p in sorted(d.iterdir())}}
    files = sorted(set(res['base']['files']) | set(res['new']['files']))
    same = {f: res['base']['files'].get(f) == res['new']['files'].get(f) for f in files}
    report['photographs'][tag] = {'exits': [res['base']['exit'], res['new']['exit']], 'files': len(files),
                                  'identical': sum(same.values()), 'differ': [f for f in files if not same[f]],
                                  'sha256': res['new']['files'], 'stdout_new': res['new']['stdout']}
    print(tag, json.dumps(report['photographs'][tag]['exits']), report['photographs'][tag]['identical'], 'of',
          len(files), 'identical; differ:', report['photographs'][tag]['differ'], flush=True)
    for name in ('base', 'new'):
        for p in (out / tag / name).iterdir():
            p.unlink()
(out / 'same.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
