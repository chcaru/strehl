"""Round 2 review: one history record without `sha256` (an older or damaged record) beside real ones.
find_sdr_partner (34038912) on candidate 13's batch-1 HDR file, with the history as written and with
that record added. Writes only r2/oldhist.

  python -B r2_oldhist.py
"""
import json
import sys
from pathlib import Path

R = Path(r'C:\strehl-scratch\impl\review-site')
cat = json.loads((R / 'hist-r2/Strehl/projects.json').read_text(encoding='utf-8'))
cat['photo_exports'].append({'id': 'x', 'version': 'y', 'path': 'C:/nowhere/old.avif', 'created': 1,
                             'settings': {'format': 'avif'}, 'bytes': 123})
(R / 'r2/oldhist/Strehl').mkdir(parents=True, exist_ok=True)
(R / 'r2/oldhist/Strehl/projects.json').write_text(json.dumps(cat), encoding='utf-8')
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\review-site\tools\photos')
import build_photos as bp  # noqa: E402
for label, d in (('as written', R / 'hist-r2/Strehl'), ('plus one record without sha256', R / 'r2/oldhist/Strehl')):
    bp.STREHL_DIR = d
    bp._STREHL_HISTORY.clear()
    p = bp.find_sdr_partner(R / 'scen2/b1-pair/run-result-HDR.avif')
    print(label, '->', p.path and p.path.name, '|', p.note)
