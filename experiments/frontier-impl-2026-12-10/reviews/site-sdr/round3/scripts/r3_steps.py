"""Round 3 review of site-sdr, check B: the README's step 4 and step 5 checks, run in scratch.

A scratch repository root holds round 3's build_photos.py (1090475e, ALBUMS as committed),
build_travel_assets.py, the excluded list and the committed manifest. Staging and HDR output in scratch.
History: a copy of the owner's projects.json taken with round 3's own open_without_holding (full
sharing; never blocks a Strehl save). This PC's ffmpeg. R2/Cloudflare/AWS variables removed.
Runs step 4's two commands as written (album macro), then step 5's git diff equivalent: the manifest
against the committed one, per album and photograph.

  python -I r3_steps.py
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

R = Path(r'C:\strehl-scratch\impl\review-site\r3')
WT = Path(r'C:\strehl-scratch\impl\wt\review-site')
sys.path.insert(0, str(WT / 'tools' / 'photos'))
import build_photos as bp  # noqa: E402

arm = R / 'repo'
(arm / 'tools' / 'photos').mkdir(parents=True)
(arm / 'app' / 'src' / 'data').mkdir(parents=True)
for n in ('build_photos.py', 'build_travel_assets.py', 'excluded-photos.json'):
    shutil.copyfile(WT / 'tools' / 'photos' / n, arm / 'tools' / 'photos' / n)
shutil.copyfile(WT / 'app' / 'src' / 'data' / 'photos.json', arm / 'app' / 'src' / 'data' / 'photos.json')
hist = R / 'hist' / 'Strehl'
hist.mkdir(parents=True)
with bp.open_without_holding(Path(r'C:\Users\chris\AppData\Local\Strehl\projects.json')) as f:
    (hist / 'projects.json').write_bytes(f.read())
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('R2_', 'CLOUDFLARE_', 'AWS_'))}
env.update(PHOTOS_STAGING_DIR=str(R / 'staging'), LOCALAPPDATA=str(R / 'hist'))
log = []
for cmd in (['python', 'tools/photos/build_photos.py', 'macro'],
            ['python', 'tools/photos/build_travel_assets.py', 'macro', '--hdr-only']):
    p = subprocess.run(cmd, cwd=arm, env=env, capture_output=True, text=True)
    log.append(f'$ {" ".join(cmd)}\nexit {p.returncode}\n{p.stdout}{p.stderr}')
    print(log[-1][-2500:], flush=True)
    if p.returncode:
        break
(R / 'steps.log').write_text('\n'.join(log), encoding='utf-8')
old = json.loads((WT / 'app' / 'src' / 'data' / 'photos.json').read_text(encoding='utf-8'))
new = json.loads((arm / 'app' / 'src' / 'data' / 'photos.json').read_text(encoding='utf-8'))
diff = {'generatedAt_changed': old.get('generatedAt') != new.get('generatedAt')}
oa, na = {a['id']: a for a in old['albums']}, {a['id']: a for a in new['albums']}
for aid in sorted(set(oa) | set(na)):
    o = {p['id']: p for p in oa.get(aid, {}).get('photos', [])}
    n = {p['id']: p for p in na.get(aid, {}).get('photos', [])}
    ch = {'removed': sorted(set(o) - set(n)), 'added': sorted(set(n) - set(o)),
          'changed': sorted(k for k in set(o) & set(n) if o[k] != n[k]),
          'other_keys_changed': sorted(k for k in set(oa.get(aid, {})) | set(na.get(aid, {}))
                                       if k != 'photos' and oa.get(aid, {}).get(k) != na.get(aid, {}).get(k))}
    if any(ch.values()):
        diff[aid] = ch
for k in sorted(set(o) & set(n)) if 'macro' in oa else []:
    pass
mo = {p['id']: p for p in oa['macro']['photos']}
mn = {p['id']: p for p in na['macro']['photos']}
diff['macro_changed_fields'] = {k: sorted(f for f in set(mo[k]) | set(mn[k]) if mo[k].get(f) != mn[k].get(f))
                                for k in set(mo) & set(mn) if mo[k] != mn[k]}
(R / 'manifest-diff.json').write_text(json.dumps(diff, indent=1), encoding='utf-8')
print(json.dumps(diff, indent=1))
