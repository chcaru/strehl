#!/usr/bin/env python3
"""Stand-in Pi files (review qf-review-key), run as root in WSL.

reset KEY      fresh settings (owner 1000:1000, 0600, folder 0750), no backups, host restarted
inspect        JSON: the settings' key, the folder's entries with owner and mode, the host's state
lock SECONDS   hold an flock on the settings file as a deploy does, for SECONDS
trylock        try the deploy's flock on the settings file now: prints locked or free
cmdlines       every process's command line, joined (for a leak check by the caller)
"""
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time

BASE = '/tmp/qf-review-key'
ETC = BASE + '/etc'
CFG = ETC + '/headless.json'
UID = GID = 1000

cmd = sys.argv[1]
if cmd == 'touch':
    open(sys.argv[2], 'w').close()
elif cmd == 'reset':
    for d in ('etc', 'ram', 'state'):
        shutil.rmtree(os.path.join(BASE, d), ignore_errors=True)
    for d in ('etc', 'ram', 'state', 'run'):
        os.makedirs(os.path.join(BASE, d), exist_ok=True)
    for f in ('lock', 'job.done', 'systemctl.log'):
        p = os.path.join(BASE, 'run', f)
        if os.path.exists(p):
            os.unlink(p)
    os.chmod(ETC, 0o750)
    os.chown(ETC, UID, GID)
    cfg = {'bind': '0.0.0.0:18787', 'pairing_key': sys.argv[2], 'bridge': '/opt/none',
           'journal_directory': BASE + '/state/journal',
           'transfer': {'receiver': 'http://192.0.2.2:1', 'key': 'f' * 48, 'lan': '10.0.0.0/24',
                        'ram_directory': BASE + '/ram', 'state_directory': BASE + '/state'}}
    if len(sys.argv) > 3 and sys.argv[3] == 'twice':
        cfg['transfer']['key'] = sys.argv[2]
    with open(CFG, 'w') as f:
        json.dump(cfg, f, indent=2)
        f.write('\n')
    os.chmod(CFG, 0o600)
    os.chown(CFG, UID, GID)
    sc = os.path.dirname(os.path.abspath(__file__)) + '/bin/systemctl'
    subprocess.run([sc, 'restart', 'strehl-capture.service'], check=True)
    print('reset')
elif cmd == 'inspect':
    out = {'key': json.load(open(CFG)).get('pairing_key'), 'files': []}
    for n in sorted(os.listdir(ETC)):
        st = os.lstat(os.path.join(ETC, n))
        out['files'].append({'name': n, 'uid': st.st_uid, 'gid': st.st_gid,
                             'mode': oct(st.st_mode & 0o7777)})
    st = os.stat(ETC)
    out['dir'] = {'uid': st.st_uid, 'mode': oct(st.st_mode & 0o7777)}
    sc = os.path.dirname(os.path.abspath(__file__)) + '/bin/systemctl'
    out['active'] = subprocess.run([sc, 'is-active', 'x'], capture_output=True,
                                   text=True).stdout.strip()
    print(json.dumps(out))
elif cmd == 'lock':
    f = open(CFG, 'rb')
    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    print('locked', flush=True)
    time.sleep(float(sys.argv[2]))
elif cmd == 'trylock':
    f = open(CFG, 'rb')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print('free')
    except BlockingIOError:
        print('locked')
elif cmd == 'cat-log':
    try:
        print(open(BASE + '/run/systemctl.log').read().splitlines()[-1])
    except (OSError, IndexError):
        print('')
elif cmd == 'cmdlines':
    parts = []
    for p in os.listdir('/proc'):
        if p.isdigit():
            try:
                parts.append(open('/proc/%s/cmdline' % p, 'rb').read().replace(b'\0', b' ')
                             .decode('utf-8', 'replace'))
                parts.append(open('/proc/%s/environ' % p, 'rb').read().replace(b'\0', b' ')
                             .decode('utf-8', 'replace'))
            except OSError:
                pass
    print(json.dumps(parts))
