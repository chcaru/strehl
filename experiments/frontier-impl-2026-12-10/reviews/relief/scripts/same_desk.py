"""Review of lane relief, point 5: off is candidate 14, through the desktops themselves.

One scratch copy of a run; three sessions in turn on it: candidate 14's packaged desktop, this branch's desktop
(built here from cc23892bb), and this branch's desktop with a Relief file holding 0 beside the edits. Each, with
STREHL_GAIN_MAP=on, exports through the control interface: JPEG, PNG, 16-bit TIFF sRGB, TIFF Display P3, SDR AVIF,
HDR AVIF, the gain-map AVIF (AVIF at speed 10), then the Export station's ticked presets (the owner's presets
copied, without their destinations: Web as the owner has it, and Print). Files are compared byte for byte, and by
decoded pixels where the bytes differ.

  python -I same_desk.py <tag> <work>
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

tag, work = sys.argv[1], Path(sys.argv[2]).resolve()
work.mkdir(parents=True)
run = desk.make_run(tag, work / 'run')
report = {'tag': tag, 'exe': {k: desk.sha(desk.EXE[k]) for k in ('c14', 'new')}, 'sessions': {}}
EXPORTS = [('jpeg', {'color_space': 'srgb', 'hdr': False}),
           ('png', {'color_space': 'srgb', 'hdr': False}),
           ('tiff', {'color_space': 'srgb', 'hdr': False}),
           ('tiff-p3', {'color_space': 'display_p3', 'hdr': False}),
           ('avif-sdr', {'color_space': 'srgb', 'hdr': False, 'speed': 10}),
           ('avif-hdr', {'color_space': 'rec2020', 'hdr': True, 'speed': 10}),
           ('avif-gainmap', {'color_space': 'rec2020', 'hdr': True, 'speed': 10, 'gain_map': True})]


def presets(session_work):
    p = session_work / 'export-presets.json'
    data = json.loads(p.read_text(encoding='utf-8'))
    data['destinations'] = {}
    data['names'] = {}
    for preset in data['presets']:
        preset['enabled'] = preset['name'] in ('Web', 'Print')
    p.write_text(json.dumps(data, indent=2), encoding='utf-8')


for label, build in (('c14', 'c14'), ('new', 'new'), ('new-relief0', 'new')):
    relief = run / 'result.strehl-relief.json'
    if label == 'new-relief0':
        relief.write_text(json.dumps({'format': 1, 'relief': 0.0}), encoding='utf-8')
    edits_before = desk.sha(run / 'result.strehl-edits.json')
    s = desk.Session(desk.EXE[build], work / label, tag, run, extra={'STREHL_GAIN_MAP': 'on'}, presets=True)
    presets(work / label)
    snap = s.snapshot()
    entry = {'relief': snap.get('relief'), 'relief_held': snap.get('relief_held'), 'files': {}}
    for name, fields in EXPORTS:
        fmt = name.split('-')[0]
        t = time.monotonic()
        f = s.export(f'{label}-{name}', fmt, fields)
        dest = work / 'files' / label / f'{name}{f.suffix}'
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(f), dest)
        entry['files'][name] = {'path': str(dest), 'sha256': desk.sha(dest), 'seconds_indicative': round(time.monotonic() - t, 1)}
        print(label, name, entry['files'][name], flush=True)
    # The ticked presets, through the control interface's export_ticked_presets.
    before = {p for p in work.rglob('*') if p.is_file()}
    code, reply = s.call({'operation': 'export_ticked_presets'})
    entry['ticked'] = [code, json.dumps(reply)[:400]]
    time.sleep(5)
    snap = s.wait_idle(limit=1800)
    entry['station'] = json.dumps(snap.get('export_capabilities', {}).get('station'))[:600]
    new = sorted(p for p in work.rglob('*') if p.is_file() and p not in before and 'state' not in p.parts
                 and p.suffix.lower() in ('.avif', '.tif', '.tiff', '.jpg', '.png', '.json'))
    for p in new:
        dest = work / 'files' / label / ('ticked-' + p.name)
        shutil.move(str(p), dest)
        entry['files']['ticked-' + p.name] = {'path': str(dest), 'sha256': desk.sha(dest)}
        print(label, 'ticked', p.name, flush=True)
    entry['close'] = s.close()
    entry['edits_unchanged'] = desk.sha(run / 'result.strehl-edits.json') == edits_before
    entry['relief_file_after'] = relief.read_text(encoding='utf-8') if relief.exists() else None
    report['sessions'][label] = entry
    if relief.exists():
        relief.unlink()
(work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
