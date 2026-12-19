"""qf-restack: copy each subject's develop recipe from the owner's run folder (read only) into scratch and say
what it holds that matters here: backdrop (ground key), regions with a source range (would make the desktop pass
--region-recipe), crop, ground spots, and the file's time and SHA-256.

    python -I recipes.py <out dir>
"""
import datetime
import hashlib
import json
import pathlib
import shutil
import sys

RUNS = {
    'ggs': 'strehl-1796517716087-30520-0',
    'gs': 'strehl-1796501579584-8236-0',
    'gw': 'strehl-1796502948836-8236-1',
    'dfly': 'strehl-1795715293316-42828-0',
    'bfly': 'strehl-1796662060204-26336-0',
    'hq': 'strehl-1795373067952-16708-0',
    'lyc': 'strehl-1795436071822-21884-0',
}
ROOT = pathlib.Path(r'C:\Users\chris\Pictures\Strehl')
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for tag, run in RUNS.items():
    src = ROOT / run / 'result.strehl-edits.json'
    dst = out / ('%s.strehl-edits.json' % tag)
    shutil.copyfile(src, dst)
    raw = dst.read_bytes()
    r = json.loads(raw)
    regions = r.get('regions') or []
    src_regions = [g for g in regions if g.get('source_range')]
    print('%s run %s recipe mtime %s sha256 %s bytes %d' % (
        tag, run, datetime.datetime.fromtimestamp(src.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
        hashlib.sha256(raw).hexdigest()[:16], len(raw)))
    print('   keys', sorted(r.keys()))
    print('   backdrop', json.dumps(r.get('backdrop')), 'ground_key_seeded', r.get('ground_key_seeded'))
    print('   regions %d, with source range %d; crop %s' % (len(regions), len(src_regions), json.dumps(r.get('crop'))))
    print('   ground_spots %d' % len(r.get('ground_spots') or []))
    for k in ('look', 'tone', 'exposure', 'white_balance', 'version'):
        if k in r:
            s = json.dumps(r[k])
            print('   %s %s' % (k, s[:300]))
