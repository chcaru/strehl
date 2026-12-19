"""Candidate 21: the new Checks sentence in a running desktop, on a reopened render (no new render).

    python -I checksline21.py OUT.json TAG=EXE [TAG=EXE ...]

For each identity render TAG (c21\\work\\<TAG>: result.tiff and out\\render.log, the engine's own output with its
STREHL_UI_PROGRESS lines), a scratch run folder gets copies of both, a scratch catalog one Saved record pointing at
it, and the desktop EXE (a scratch copy) opens it headless (`launch --open-run`, a dead-end Capture settings file,
scratch LOCALAPPDATA and output). The snapshot's `diagnostics.checks` is read (the Stack tab's Checks, reopened
from the saved log), the highlights row kept, and an offscreen screenshot of the Stack station drawn. Nothing of
the owner's is read or written; the desktop is stopped through `shutdown`.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import time

C = pathlib.Path(r'C:\strehl-scratch\impl\integration\c21')
CTL = r'C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py'
outp = sys.argv[1]
res = {}
for arg in sys.argv[2:]:
    tag, exe = arg.split('=', 1)
    src = C / 'work' / tag
    base = C / 'checksline' / ('%s-%s' % (tag, pathlib.Path(exe).parent.name))
    if base.exists():
        shutil.rmtree(base)
    run = base / 'run'
    for d in (run, base / 'state', base / 'out', base / 'desk'):
        d.mkdir(parents=True)
    shutil.copyfile(src / 'result.tiff', run / 'result.tiff')
    shutil.copyfile(src / 'out' / 'render.log', run / 'render.log')
    (base / 'capture.json').write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(base / 'receiver.json')}), encoding='utf-8')
    record = {"directory": str(run), "source": str(run), "output": str(run / 'result.tiff'),
              "log": str(run / 'render.log'), "label": "candidate 21 checks (%s)" % tag, "created": 1797600000,
              "status": "Saved", "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None,
              "workers": 1}
    (base / 'catalog.json').write_text(json.dumps({"layout": {}, "runs": [record], "nodes": [], "selected": None,
                                                   "next_node_id": 1}, indent=2), encoding='utf-8')
    env = {k: v for k, v in __import__('os').environ.items() if not k.startswith('STREHL_')}
    env['LOCALAPPDATA'] = str(base / 'state')
    cmd = [sys.executable, '-I', CTL, '--exe', exe, '--session-file', str(base / 'desk' / 'ready.json'),
           '--timeout', '180']
    r = subprocess.run(cmd + ['launch', '--open-run', str(run), '--catalog', str(base / 'catalog.json'),
                              '--output-dir', str(base / 'out'), '--capture-settings', str(base / 'capture.json')],
                       capture_output=True, text=True, env=env)
    row = {'launch': r.returncode}
    end = time.time() + 300
    checks = None
    while time.time() < end:
        s = subprocess.run(cmd + ['snapshot'], capture_output=True, text=True, env=env)
        try:
            d = json.loads(s.stdout.strip().splitlines()[-1])['data']['result']
        except (ValueError, IndexError, KeyError, TypeError):
            time.sleep(2)
            continue
        checks = (d.get('diagnostics') or {}).get('checks')
        if d.get('photo_ready') and checks:
            break
        time.sleep(2)
    row['checks'] = checks
    row['highlights'] = [c for c in (checks or []) if 'ighlight' in json.dumps(c)]
    row['shutdown'] = subprocess.run(cmd + ['shutdown'], capture_output=True, text=True, env=env).returncode
    time.sleep(3)
    shot = subprocess.run([sys.executable, '-I', CTL, '--exe', exe, '--timeout', '300', 'screenshot', '--open-run',
                           str(run), '--catalog', str(base / 'catalog.json'), '--route', 'stack', '--capture-settings',
                           str(base / 'capture.json'), '--output-dir', str(base / 'out'), '--size', '1680x1050',
                           '--png', str(C / 'checksline' / ('%s-%s-stack.png' % (tag, pathlib.Path(exe).parent.name)))],
                          capture_output=True, text=True, env=env)
    row['screenshot'] = [shot.returncode, (shot.stdout + shot.stderr).strip()[-200:]]
    res['%s %s' % (tag, exe)] = row
    print(tag, exe, json.dumps(row['highlights'])[:400], flush=True)
pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
