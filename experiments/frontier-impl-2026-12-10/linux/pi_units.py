"""systemd-analyze verify on copies of provision-pi.py's units, in a temporary folder on the Pi.

usage: pi_units.py <provision-pi.py> <label>
Creates /home/strehl/lane-linux-units-<stamp>, verifies, deletes it and confirms it is gone.
Installs, enables, starts nothing. Prints no key.
"""
import base64
import json
import pathlib
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/experiments/sony-edup-2026-11-12')
from remote import ssh  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent
import ast  # noqa: E402

# The units as provision-pi.py writes them (its write(): text.rstrip()+'\n'), read with ast; none of it runs.
units = {}
for node in ast.walk(ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))):
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'write'
            and len(node.args) >= 2 and all(isinstance(a, ast.Constant) for a in node.args[:2])
            and node.args[0].value.startswith('/etc/systemd/system/')):
        units[node.args[0].value.rsplit('/', 1)[1]] = base64.b64encode(
            (node.args[1].value.rstrip() + '\n').encode()).decode()
assert len(units) == 5, sorted(units)
folder = f'/home/strehl/lane-linux-units-{int(time.time())}'

REMOTE = r'''
import base64, hashlib, json, os, pathlib, shutil, subprocess
units = json.loads(UNITS)
folder = pathlib.Path(FOLDER)
assert not folder.exists()
folder.mkdir(mode=0o700)
out = {'folder': str(folder)}
try:
    for name, b in units.items():
        (folder / name).write_bytes(base64.b64decode(b))
    order = ['run-strehl\\x2draw.mount', 'strehl-radio.service', 'strehl-capture.service',
             'strehl-hold-watchdog.service', 'strehl-hold-watchdog.timer']
    out['verify'] = {}
    for name in order:
        r = subprocess.run(['systemd-analyze', 'verify', '--man=no', str(folder / name)],
                           capture_output=True, text=True)
        out['verify'][name] = {'exit': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
    r = subprocess.run(['systemd-analyze', 'verify', '--man=no', str(folder / 'strehl-hold-watchdog.service'),
                        str(folder / 'strehl-hold-watchdog.timer')], capture_output=True, text=True)
    out['verify']['watchdog pair'] = {'exit': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
    # Control: a watchdog unit with a missing program and an unknown key must fail.
    bad = (folder / 'strehl-hold-watchdog.service').read_text().replace(
        '/opt/strehl-capture/strehl-capture-headless', '/opt/strehl-capture/no-such-program') + 'ProtectSystm=strict\n'
    (folder / 'control-broken.service').write_text(bad)
    r = subprocess.run(['systemd-analyze', 'verify', '--man=no', str(folder / 'control-broken.service')],
                       capture_output=True, text=True)
    out['verify']['control-broken'] = {'exit': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
    out['installed_same'] = {}
    for name in order:
        p = pathlib.Path('/etc/systemd/system') / name
        out['installed_same'][name] = (p.read_bytes() == (folder / name).read_bytes()) if p.exists() else 'not installed'
    out['exe'] = os.access('/opt/strehl-capture/strehl-capture-headless', os.X_OK)
finally:
    shutil.rmtree(folder)
out['gone'] = not folder.exists()
print(json.dumps(out))
'''.replace('UNITS', repr(json.dumps(units))).replace('FOLDER', repr(folder))

r = ssh(REMOTE, host='10.0.0.178', timeout=120)
if r.returncode:
    print('ssh exit', r.returncode, r.stderr[-800:])
    sys.exit(r.returncode)
data = json.loads(r.stdout)
(OUT / f'pi-units-{sys.argv[2]}.json').write_text(json.dumps(data, indent=2) + '\n')
print(json.dumps(data, indent=2))
