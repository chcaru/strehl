"""Lane rig, session 2 (on-rig acceptance): the Pi side, over SSH (experiments/sony-edup-2026-11-12/remote.py,
key and known-hosts from outputs/pi-capture-2026-11-11/private; nothing of them is printed).

    python pi.py look                 read only: host unit (MainPID, start, NRestarts), timer, heartbeat age,
                                      holds folder, /etc/strehl-capture/holds.json, the test hold's log, binaries' hashes,
                                      backups in /root (names only)
    python pi.py place                root: install the test hold program and holds.json (contents below)
    python pi.py unplace              root: remove holds.json and the test hold program (the programs folder stays)
    python pi.py testlog              the test hold's log (one line per hold / release / check)
    python pi.py kill-host            root: SIGKILL the host's MainPID (the process the deploy started)
    python pi.py reboot               root: reboot the Pi

No camera, lamp, plug or thermostat command is sent from here.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(pathlib.Path('C:/dev/blog/death-of-software/projects/strehl/experiments/sony-edup-2026-11-12')))
from remote import ssh  # noqa: E402

HOST = '10.0.0.178'
PROG = '/usr/local/lib/strehl-capture/holds/strehl-test-hold'
HOLDS = '/etc/strehl-capture/holds.json'
TEST_LOG = '/var/lib/strehl-capture/test-hold.log'

# The harmless host hold: one line per call into the state folder, nothing else.
TEST_PROGRAM = r'''#!/bin/sh
# strehl-test-hold: a harmless hold for the on-rig acceptance (lane rig, 2026-12-11).
# It changes nothing: each call appends one line to /var/lib/strehl-capture/test-hold.log.
LOG=/var/lib/strehl-capture/test-hold.log
now=$(date +%s.%N)
case "$1" in
  hold)    echo "$now hold pid=$$ ppid=$PPID" >> "$LOG"; echo "test-$now" ;;
  release) echo "$now release token=${2:-$STREHL_HOLD_TOKEN}" >> "$LOG" ;;
  check)   last=$(grep -E ' (hold|release) ' "$LOG" 2>/dev/null | tail -n 1 | cut -d' ' -f2)
           echo "$now check last=$last" >> "$LOG"
           [ "$last" = hold ] && exit 0
           exit 1 ;;
  *)       exit 2 ;;
esac
'''

# Two holds: the test line on the host, and the heating on the desktop (its programs are in the desktop's own
# holds.json in the session's --capture-settings folder). Settle times are short so that the session stays
# bounded; they are not a recommendation (the night's settle after a furnace run was over 11 min).
HOLDS_FILE = {
    'holds': [
        {'name': 'Test line', 'route': 'command', 'on': 'host',
         'hold': [PROG, 'hold'], 'release': [PROG, 'release'], 'check': [PROG, 'check'],
         'timeout_s': 10, 'settle_s': 30, 'max_minutes': 60, 'when': 'always', 'on_fail': 'stop'},
        {'name': 'Heating', 'route': 'command', 'on': 'desktop',
         'timeout_s': 60, 'settle_s': 120, 'max_minutes': 60, 'when': 'always', 'on_fail': 'stop'},
    ]
}

LOOK = r'''
import hashlib, json, os, subprocess, time
def sh(*a):
    p = subprocess.run(a, capture_output=True, text=True)
    return p.stdout.strip()
out = {}
out['unit'] = sh('systemctl', 'show', 'strehl-capture', '-p', 'MainPID,ExecMainStartTimestamp,NRestarts,ActiveState')
out['timer'] = sh('systemctl', 'show', 'strehl-hold-watchdog.timer', '-p', 'ActiveState,UnitFileState,LastTriggerUSec')
hb = '/var/lib/strehl-capture/holds/watchdog.heartbeat'
up = float(open('/proc/uptime').read().split()[0])
try:
    out['heartbeat'] = {'mtime_age_s': round(time.time() - os.stat(hb).st_mtime, 1)}
except OSError as e:
    out['heartbeat'] = str(e.strerror)
d = '/usr/local/lib/strehl-capture/holds'
try:
    st = os.stat(d)
    out['programs_dir'] = {'mode': oct(st.st_mode & 0o7777), 'uid': st.st_uid, 'gid': st.st_gid, 'files': sorted(os.listdir(d))}
except OSError as e:
    out['programs_dir'] = str(e.strerror)
out['holds_json'] = os.path.exists('/etc/strehl-capture/holds.json')
try:
    out['test_log_tail'] = open('/var/lib/strehl-capture/test-hold.log').read().splitlines()[-8:]
except OSError:
    out['test_log_tail'] = None
for n in ('strehl-capture-headless', 'strehl-sony-ptp'):
    try:
        out[n] = hashlib.sha256(open('/opt/strehl-capture/' + n, 'rb').read()).hexdigest()[:12]
    except OSError as e:
        out[n] = str(e.strerror)
out['uptime_s'] = round(up)
print(json.dumps(out))
'''

def run(code, root=False, timeout=60):
    r = ssh(code, host=HOST, root=root, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def place():
    code = (
        'import json, os, subprocess\n'
        'prog = %r\nholds = %r\n'
        'os.makedirs(os.path.dirname(prog), exist_ok=True)\n'
        'tmp = prog + ".rig-new"\n'
        'open(tmp, "w").write(%r)\n'
        'subprocess.run(["install", "-o", "root", "-g", "root", "-m", "0755", tmp, prog], check=True)\n'
        'os.remove(tmp)\n'
        'tmp = holds + ".rig-new"\n'
        'open(tmp, "w").write(%r)\n'
        'subprocess.run(["install", "-o", "root", "-g", "root", "-m", "0644", tmp, holds], check=True)\n'
        'os.remove(tmp)\n'
        'print(json.dumps({"prog": oct(os.stat(prog).st_mode & 0o7777), "holds": oct(os.stat(holds).st_mode & 0o7777)}))\n'
    ) % (PROG, HOLDS, TEST_PROGRAM, json.dumps(HOLDS_FILE, indent=1) + '\n')
    return run(code, root=True)


def unplace():
    code = (
        'import json, os\n'
        'gone = []\n'
        'for p in (%r, %r):\n'
        '    if os.path.exists(p):\n'
        '        os.remove(p); gone.append(p)\n'
        'print(json.dumps({"removed": gone}))\n'
    ) % (HOLDS, PROG)
    return run(code, root=True)


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'look':
        rc, o, e = run(LOOK)
    elif op == 'place':
        rc, o, e = place()
    elif op == 'unplace':
        rc, o, e = unplace()
    elif op == 'testlog':
        rc, o, e = run('print(open(%r).read())' % TEST_LOG)
    elif op == 'kill-host':
        rc, o, e = run('import subprocess,os,signal\n'
                       'pid=int(subprocess.run(["systemctl","show","strehl-capture","-p","MainPID","--value"],capture_output=True,text=True).stdout)\n'
                       'assert pid>1\nos.kill(pid, signal.SIGKILL)\nprint("killed", pid)\n', root=True)
    elif op == 'block-restart':
        # a runtime drop-in (gone at the next boot): systemd does not restart the host after a kill
        rc, o, e = run('import os,subprocess\nd="/run/systemd/system/strehl-capture.service.d"\nos.makedirs(d,exist_ok=True)\n'
                       'open(d+"/rig-norestart.conf","w").write("[Service]\\nRestart=no\\n")\n'
                       'subprocess.run(["systemctl","daemon-reload"],check=True)\n'
                       'print(subprocess.run(["systemctl","show","strehl-capture","-p","Restart"],capture_output=True,text=True).stdout.strip())\n', root=True)
    elif op == 'unblock-restart':
        rc, o, e = run('import os,subprocess\np="/run/systemd/system/strehl-capture.service.d/rig-norestart.conf"\n'
                       'os.path.exists(p) and os.remove(p)\n'
                       'd=os.path.dirname(p)\nos.path.isdir(d) and not os.listdir(d) and os.rmdir(d)\n'
                       'subprocess.run(["systemctl","daemon-reload"],check=True)\n'
                       'print(subprocess.run(["systemctl","show","strehl-capture","-p","Restart,ActiveState,MainPID"],capture_output=True,text=True).stdout.strip())\n', root=True)
    elif op in ('stop-host', 'start-host'):
        verb = 'stop' if op == 'stop-host' else 'start'
        rc, o, e = run('import subprocess\nr=subprocess.run(["systemctl","%s","strehl-capture"],capture_output=True,text=True)\n'
                       'print("exit", r.returncode, subprocess.run(["systemctl","show","strehl-capture","-p","ActiveState,MainPID"],capture_output=True,text=True).stdout.strip())\n' % verb,
                       root=True, timeout=300)
    elif op == 'reboot':
        rc, o, e = run('import subprocess\nsubprocess.Popen(["systemctl","reboot"])\nprint("reboot asked")\n', root=True)
    else:
        raise SystemExit(__doc__)
    print(o.strip())
    if e.strip():
        print('stderr:', e.strip()[-1500:])
    sys.exit(rc)
