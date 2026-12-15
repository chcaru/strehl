"""Round 3 review of site-sdr, check A: does the site's history read stand in the way of the real Strehl
saving its catalog?

The packaged candidate 13, headless, on the scratch desktop of desk.py (scratch LOCALAPPDATA, catalog
WORK\\state\\Strehl\\catalog.json, dead-end capture settings, the scratch white-scarab run). Strehl saves
that catalog with `Catalog::save` (workspace-history.rs: temporary file, then std::fs::rename over it).
Each "Save version" (agent operation save_edit_version) adds a photo version and saves the catalog.

For each arm a reader process loops on the catalog for the whole arm: open, read, hold 20 ms, close.
  r2: Python's own open(), as round 2's strehl_history read it (path.read_text).
  r3: round 3's build_photos.open_without_holding (1090475e), the code itself, imported.
Meanwhile N saves are made; after each, the snapshot's photo_history.error is read. Then the catalog on
disk is checked for the versions. Arms in the order given.

  python -I desk3.py WORK N ARM [ARM ...]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import desk  # noqa: E402

READER = r'''
import sys, time
sys.path.insert(0, r"C:\strehl-scratch\impl\wt\review-site\tools\photos")
arm, path, stop = sys.argv[1], sys.argv[2], sys.argv[3]
import os
if arm == "r3":
    import build_photos as bp
    opener = lambda: bp.open_without_holding(path)
else:
    opener = lambda: open(path, "rb")
n = err = 0
while not os.path.exists(stop):
    try:
        with opener() as f:
            f.read()
            time.sleep(0.02)
        n += 1
    except OSError:
        err += 1
    time.sleep(0.001)
print(f"{arm}: {n} reads held 20 ms each, {err} read errors", flush=True)
'''


def main():
    work = Path(sys.argv[1]).resolve()
    n = int(sys.argv[2])
    arms = sys.argv[3:]
    catalog = desk.state(work) / 'catalog.json'
    reader_py = work / 'reader.py'
    reader_py.write_text(READER, encoding='utf-8')
    d = desk.Desk(work, 'saves').launch()
    report = {}
    for arm in arms:
        stop = work / f'stop-{arm}'
        if stop.exists():
            stop.unlink()
        before = len(json.loads(catalog.read_text(encoding='utf-8'))['photo_versions'])
        reader = subprocess.Popen([sys.executable, '-I', str(reader_py), arm, str(catalog), str(stop)],
                                  stdout=subprocess.PIPE, text=True)
        time.sleep(1.0)
        results = []
        for i in range(n):
            snap = d.ctl('snapshot')
            rev = json.loads(snap[1])['data']['revision']
            req = work / 'req.json'
            req.write_text(json.dumps({'expected_revision': rev,
                                       'command': {'operation': 'save_edit_version',
                                                   'name': f'review {arm} {i + 1}'}}), encoding='utf-8')
            code, out, err = d.ctl('call', '--request', str(req))
            deadline = time.monotonic() + 120
            while True:
                time.sleep(0.5)
                ph = d.snapshot()['photo_history']
                if not ph['busy'] or time.monotonic() > deadline:
                    break
            results.append({'call_exit': code, 'busy': ph['busy'], 'error': ph['error'], 'status': ph['status']})
            print(arm, i + 1, json.dumps(results[-1]), flush=True)
        stop.write_text('stop')
        reader_out = reader.communicate(timeout=60)[0].strip()
        after = len(json.loads(catalog.read_text(encoding='utf-8'))['photo_versions'])
        report[arm] = {'saves': results, 'errors': sum(1 for r in results if r['error']),
                       'versions_on_disk_before': before, 'versions_on_disk_after': after, 'reader': reader_out}
        print(arm, json.dumps({k: v for k, v in report[arm].items() if k != 'saves'}), flush=True)
    report['close'] = d.close()
    print(report['close'])
    (work / 'report-saves.json').write_text(json.dumps(report, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
