"""The owner's Web file itself: the Export station's Web preset (owner's settings, destinations removed, only Web
ticked) through this branch's desktop, Relief off and Relief 1.00, on one run copy. Compare with codec.py.
  python -I webfile.py <tag> <work>"""
import json, shutil, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk
tag, work = sys.argv[1], Path(sys.argv[2]).resolve()
work.mkdir(parents=True)
run = desk.make_run(tag, work / 'run')
out = {}
import os
LABELS = [('exp005', None)] if os.environ.get('EXP') else [('off', None), ('on', 1.0)]
for label, relief in LABELS:
    w = work / label
    w.mkdir()
    data = json.loads((desk.OWNER_STATE / 'export-presets.json').read_text(encoding='utf-8'))
    data['destinations'] = {}; data['names'] = {}
    for p in data['presets']:
        p['enabled'] = p['name'] == 'Web'
    (w / 'export-presets.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
    R = run / 'result.strehl-relief.json'
    if relief:
        R.write_text(json.dumps({'format': 1, 'relief': relief}), encoding='utf-8')
    if label == 'exp005':
        e = run / 'result.strehl-edits.json'; r = json.loads(e.read_text(encoding='utf-8')); r['global']['exposure'] = round(r['global']['exposure'] + 0.05, 3); e.write_text(json.dumps(r, indent=2), encoding='utf-8')
    s = desk.Session(desk.EXE['new'], w, tag, run, extra={'STREHL_GAIN_MAP': 'on'})
    before = {p for p in run.rglob('*') if p.is_file()}
    out[label] = {'relief': s.snapshot().get('relief'), 'ticked': s.call({'operation': 'export_ticked_presets'})}
    time.sleep(5)
    s.wait_idle(limit=1800)
    new = [p for p in run.rglob('*') if p.is_file() and p not in before and p.suffix == '.avif']
    for p in new:
        shutil.move(str(p), work / f'{label}-{p.name}')
    out[label]['files'] = [str(work / f'{label}-{p.name}') for p in new]
    out[label]['close'] = s.close()
    if R.exists():
        R.unlink()
    print(label, json.dumps(out[label])[:400], flush=True)
(work / 'report.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
