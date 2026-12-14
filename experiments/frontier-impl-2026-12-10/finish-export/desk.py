"""Exercise the desktop's reduced export with and without the D5 switch (lane finish-export).

  python desk.py <exe> <owner-catalog> <saved-run> <run-copy> <out-dir>

The saved run's record is read from the owner's catalog (read only) and pointed at <run-copy>, a copy of
the photograph folder in scratch. For each arm, `check-display-performance.py`'s `prepare_fixture`
copies it again into a fresh fixture with its own one-record catalog and state folder; the desktop then
starts offscreen from this build with `LOCALAPPDATA` set to that state folder (so it reads no export
presets, history or settings of the owner's), a scratch `--capture-settings` file with no camera host
and its receiver settings in scratch, every other `STREHL_*` variable removed, and `STREHL_RESIZE_ORDER` unset
or `linear-first`. It opens the photograph on the Export station, whose canvas shows the selected
preset's export pixels (`render_export_preview`, the export's own staged buffer); the default first
preset is Web (JPEG, sRGB, long edge 2560, Mitchell). The screenshot is the evidence.
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

exe, owner_catalog, saved, copy, out = (pathlib.Path(a) for a in sys.argv[1:6])
HERE = pathlib.Path(__file__).resolve()
SCRIPTS = HERE.parents[3] / 'scripts'
spec = importlib.util.spec_from_file_location('audit', SCRIPTS / 'check-display-performance.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def plain(v):
    return v[4:] if isinstance(v, str) and v.startswith('\\\\?\\') else v


def remap(v):
    if isinstance(v, dict):
        return {k: remap(x) for k, x in v.items()}
    if isinstance(v, list):
        return [remap(x) for x in v]
    if isinstance(v, str):
        p = plain(v)
        if p.lower().startswith(str(saved).lower()):
            return str(copy) + p[len(str(saved)):]
    return v


data = json.loads(owner_catalog.read_text(encoding='utf-8'))
records = [r for r in data.get('runs', [])
           if pathlib.Path(plain(r.get('directory', ''))).resolve() == saved.resolve()]
assert len(records) == 1, len(records)
out.mkdir(parents=True, exist_ok=False)
source = out / 'source-catalog.json'
source.write_text(json.dumps({'layout': data.get('layout', {}), 'runs': [remap(records[0])]}, indent=2),
                  encoding='utf-8')
results = {}
for arm, value in (('off', None), ('linear-first', 'linear-first')):
    root = out / arm
    root.mkdir()
    fixture, state, protected = audit.prepare_fixture(copy, source, root)
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    if value:
        env['STREHL_RESIZE_ORDER'] = value
    env['LOCALAPPDATA'] = str(state)
    env['XDG_STATE_HOME'] = str(state)
    png = root / 'export-station.png'
    # Scratch Capture settings: no camera host, the receiver's settings in scratch too.
    settings = root / 'capture' / 'capture.json'
    settings.parent.mkdir()
    settings.write_text(json.dumps({'controller': '', 'pairing_key': '', 'lan': '10.0.0.0/24',
                                    'receiver_config': str(root / 'capture' / 'receiver.json')}),
                        encoding='utf-8')
    command = [sys.executable, '-I', str(SCRIPTS / 'strehl-control.py'), '--exe', str(exe), 'screenshot',
               '--open-run', str(fixture), '--catalog', str(state / 'Strehl' / 'projects.json'),
               '--capture-settings', str(root / 'capture' / 'capture.json'),
               '--route', 'export', '--size', '1680x1050', '--png', str(png)]
    p = subprocess.run(command, capture_output=True, text=True, env=env, timeout=300)
    (root / 'control.txt').write_text(p.stdout + p.stderr, encoding='utf-8')
    results[arm] = {'exit_code': p.returncode, 'png': str(png), 'command': command,
                    'inputs_sha256': protected}
    print(arm, 'exit', p.returncode)
(out / 'result.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
