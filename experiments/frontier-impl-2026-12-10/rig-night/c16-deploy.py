"""c16 install: run c16's deploy-pi.py against the rig's Pi with the rig's SSH options (key, known hosts, user, host
key alias, as experiments/sony-edup-2026-11-12/remote.py uses them). Addresses in the output are blanked; no key is
printed (the deploy prints none either).

    python deploy.py install [--dry-run]
    python deploy.py rollback [--dry-run]          (rollback --latest)
"""
import re
import subprocess
import sys

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/rig-day2/experiments/frontier-impl-2026-12-10/rig-night')
import pi  # noqa: E402

REPO = 'C:/dev/blog/death-of-software/projects/strehl'
PRIV = REPO + '/outputs/pi-capture-2026-11-11/private'
DEPLOY = 'C:/strehl-scratch/impl/integration/c16/pi/deploy/deploy-pi.py'
BUILD = 'C:/strehl-scratch/impl/integration/c16/pi'
remote_src = open(REPO + '/experiments/sony-edup-2026-11-12/remote.py', encoding='utf-8').read()
m = re.search(r"HostKeyAlias=([^'\"]+)['\"]\]\s*if\s+host\s*==\s*['\"]([^'\"]+)['\"]", remote_src)
args = [sys.executable, DEPLOY, pi.HOST]
op = sys.argv[1]
if op == 'install':
    args += ['install', BUILD]
elif op == 'rollback':
    args += ['rollback', '--latest']
else:
    raise SystemExit(__doc__)
args += sys.argv[2:]
args += ['--user', 'strehl', '--identity', PRIV + '/pi-admin-ed25519', '--known-hosts', PRIV + '/pi-known-hosts']
if m and pi.HOST == m.group(2):
    args += ['--host-key-alias', m.group(1)]
print('alias used:', bool(m and pi.HOST == m.group(2)), flush=True)
p = subprocess.run(args, capture_output=True, text=True)
ip = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
print(ip.sub('<addr>', p.stdout))
print(ip.sub('<addr>', p.stderr)[-3000:])
print('exit', p.returncode)
sys.exit(p.returncode)
