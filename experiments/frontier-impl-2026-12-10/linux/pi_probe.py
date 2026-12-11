"""Read-only look at the studio Pi for lane linux. Prints no key, password or pairing file.

usage: pi_probe.py <label>   (writes pi-<label>.json beside this script)
"""
import json
import pathlib
import sys

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/experiments/sony-edup-2026-11-12')
from remote import ssh  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent
HOST = '10.0.0.178'

REMOTE = r'''
import json, os, shutil, subprocess, urllib.request
def run(*a):
    r = subprocess.run(list(a), capture_output=True, text=True)
    return r.stdout.strip()
out = {}
out['show'] = run('systemctl', 'show', 'strehl-capture', '-p', 'ActiveState,SubState,MainPID,ExecMainStartTimestamp,NRestarts')
pid = run('systemctl', 'show', 'strehl-capture', '-p', 'MainPID', '--value')
out['ps'] = run('ps', '-o', 'pid,lstart,etimes,args', '-p', pid) if pid and pid != '0' else ''
out['holds_units'] = run('systemctl', 'list-unit-files', 'strehl-hold-watchdog*', '--no-legend')
out['systemd'] = run('systemctl', '--version').splitlines()[0]
out['uname'] = run('uname', '-a')
du = shutil.disk_usage(os.path.expanduser('~'))
out['home_free_gb'] = round(du.free / 1e9, 2)
out['home'] = os.path.expanduser('~')
out['cargo'] = run('sh', '-c', 'command -v cargo rustc || ls ~/.cargo/bin 2>/dev/null || true')
cfg = json.loads(open('/etc/strehl-capture/headless.json', 'rb').read())
out['state_directory'] = cfg.get('transfer', {}).get('state_directory')
out['holds_setting'] = cfg.get('holds')
out['config_keys'] = sorted(cfg.keys())
try:
    req = urllib.request.Request('http://127.0.0.1:8787/api/state', headers={'Authorization': 'Bearer ' + cfg['pairing_key']})
    with urllib.request.urlopen(req, timeout=5) as r:
        s = json.load(r)
    out['host'] = {k: s.get(k) for k in ('phase', 'busy', 'connected', 'failure')}
    out['host']['pending_frames'] = (s.get('storage') or {}).get('pending_frames')
    out['host']['schedule_stage'] = ((s.get('schedule') or {}).get('job') or {}).get('stage')
except Exception as e:
    out['host'] = 'error: ' + type(e).__name__
out['listening'] = run('ss', '-ltnH')
out['ls_home'] = run('ls', '-a', os.path.expanduser('~'))
print(json.dumps(out))
'''

r = ssh(REMOTE, host=HOST, timeout=60)
if r.returncode:
    print('ssh exit', r.returncode, r.stderr[-500:])
    sys.exit(r.returncode)
data = json.loads(r.stdout)
(OUT / f'pi-{sys.argv[1]}.json').write_text(json.dumps(data, indent=2) + '\n')
print(json.dumps(data, indent=2))
