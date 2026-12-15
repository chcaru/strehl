"""Round 3 review of site-sdr: points 2 to 4 against round 3's code (1090475e), on real candidate 13 records.

2. One export record without sha256 added to the scratch history: is the rest still used?
3. numpy made unimportable: does plan_album stop before anything is written (with the default resize),
   and does PHOTOS_SDR_LINEAR=off still plan without problems?
4. The "another export" line for batch 2's HDR file: does it name a file the site would use?
Reads the scratch histories (hist-r2) and scenario folders (scen2) of round 2; writes r3/oldhist only.

  python -B r3_points.py
"""
import importlib
import json
import sys
from pathlib import Path

R = Path(r'C:\strehl-scratch\impl\review-site')
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\review-site\tools\photos')


def fresh_bp(linear=True, numpy_ok=True):
    import os
    os.environ['PHOTOS_SDR_LINEAR'] = 'on' if linear else 'off'
    if not numpy_ok:
        sys.modules['numpy'] = None
    else:
        sys.modules.pop('numpy', None) if sys.modules.get('numpy', 1) is None else None
    if 'build_photos' in sys.modules:
        del sys.modules['build_photos']
    import build_photos as bp
    bp._STREHL_HISTORY.clear()
    return bp


# 2
cat = json.loads((R / 'hist-r2/Strehl/projects.json').read_text(encoding='utf-8'))
cat['photo_exports'].append({'id': 'x', 'version': 'y', 'path': 'C:/nowhere/old.avif', 'created': 1,
                             'settings': {'format': 'avif'}, 'bytes': 123})
(R / 'r3/oldhist/Strehl').mkdir(parents=True, exist_ok=True)
(R / 'r3/oldhist/Strehl/projects.json').write_text(json.dumps(cat), encoding='utf-8')
bp = fresh_bp()
bp.STREHL_DIR = R / 'r3/oldhist/Strehl'
p = bp.find_sdr_partner(R / 'scen2/b1-pair/run-result-HDR.avif')
print('2. one bad record ->', p.path and p.path.name, '|', p.note)

# 4
bp = fresh_bp()
bp.STREHL_DIR = R / 'hist-r2/Strehl'
p = bp.find_sdr_partner(R / 'scen2/b2-with-b3/run-result-HDR (2).avif')
print('4. batch 2 HDR ->', p.note)

# 3
for linear in (True, False):
    bp = fresh_bp(linear=linear, numpy_ok=False)
    bp.STREHL_DIR = R / 'hist-r2/Strehl'
    bp.STAGING_DIR = R / 'r3' / 'staging-plan-only'
    bp.FFMPEG = str(R / 'r2' / 'ffshim2.cmd')
    album = bp.Album('real', files={'b1-pair': R / 'scen2/b1-pair/run-result-HDR.avif'})
    plan = bp.plan_album(album, {}, False)
    print(f'3. numpy missing, PHOTOS_SDR_LINEAR={"on" if linear else "off"} -> problems:', plan.problems,
          '| staging made:', bp.STAGING_DIR.exists())
