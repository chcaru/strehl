"""Run the host crate's aarch64 test binary on the studio Pi, isolated, then remove every trace.

usage: pi_tests.py <bin folder> <label>
- refuses unless the installed host is idle (no capture, scan, pending RAW or armed schedule);
- a new folder /home/strehl/lane-linux-<stamp> holds the binaries, HOME, TMPDIR and the XDG folders;
- the tests run under `nice -n 19` with a clean environment pointing only there;
- the host's folders (/var/lib/strehl-capture, /etc/strehl-capture, /run/strehl-raw) are listed
  (names, sizes, mtimes; no content) before and after and compared;
- the host's PID and start time are read before and after;
- the folder is deleted and its absence confirmed. Prints no key.
"""
import hashlib
import json
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/experiments/sony-edup-2026-11-12')
from remote import ssh, OPTIONS  # noqa: E402

HOST = '10.0.0.178'
OUT = pathlib.Path(__file__).resolve().parent
bins = pathlib.Path(sys.argv[1])
label = sys.argv[2]
test_bin = next(p.name for p in bins.iterdir() if p.name.startswith('strehl_capture-'))
folder = f'/home/strehl/lane-linux-{int(time.time())}'
record = {'folder': folder, 'test_binary': test_bin,
          'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in bins.iterdir()}}

COMMON = r'''
import hashlib, json, os, pathlib, subprocess, urllib.request
def run(*a):
    return subprocess.run(list(a), capture_output=True, text=True).stdout.strip()
def host():
    show = run('systemctl', 'show', 'strehl-capture', '-p', 'ActiveState,MainPID,ExecMainStartTimestamp,NRestarts')
    cfg = json.loads(open('/etc/strehl-capture/headless.json', 'rb').read())
    req = urllib.request.Request('http://127.0.0.1:8787/api/state', headers={'Authorization': 'Bearer ' + cfg['pairing_key']})
    with urllib.request.urlopen(req, timeout=5) as r:
        s = json.load(r)
    st = {k: s.get(k) for k in ('phase', 'busy', 'connected', 'failure')}
    st['pending_frames'] = (s.get('storage') or {}).get('pending_frames')
    st['schedule_stage'] = ((s.get('schedule') or {}).get('job') or {}).get('stage')
    return show, st
def listing():
    rows = []
    for top in ('/var/lib/strehl-capture', '/etc/strehl-capture', '/run/strehl-raw'):
        for dp, dn, fn in os.walk(top):
            for n in sorted(dn + fn):
                p = os.path.join(dp, n)
                st = os.lstat(p)
                rows.append(f'{p}\t{st.st_size}\t{st.st_mtime_ns}')
    rows.sort()
    return {'count': len(rows), 'sha256': hashlib.sha256('\n'.join(rows).encode()).hexdigest(), 'rows': rows}
FOLDER = pathlib.Path(%r)
''' % folder


def remote(body, timeout=120):
    r = ssh(COMMON + body, host=HOST, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f'ssh exit {r.returncode}: {r.stderr[-1500:]}')
    return json.loads(r.stdout)


def save():
    (OUT / f'pi-tests-{label}.json').write_text(json.dumps(record, indent=2) + '\n')


before = remote(r'''
show, st = host()
assert not st['busy'] and not st['failure'], st
assert st['phase'] not in ('capturing', 'paused', 'scanning'), st
assert not st['pending_frames'], st
assert st['schedule_stage'] not in ('armed', 'running'), st
import shutil
free = shutil.disk_usage('/home/strehl').free
assert free > 4e9, free
assert not FOLDER.exists()
FOLDER.mkdir(mode=0o700)
for d in ('deps', 'examples', 'home', 'tmp', 'xdg/config', 'xdg/data', 'xdg/cache', 'xdg/state', 'xdg/runtime'):
    (FOLDER / d).mkdir(parents=True, mode=0o700)
print(json.dumps({'show': show, 'state': st, 'free_gb': round(free / 1e9, 2), 'listing': listing()}))
''')
record['before'] = before
save()
print('before:', before['show'].replace('\n', ' '), before['state'], before['free_gb'], 'GB free')

try:
    for name, sub in ((test_bin, 'deps'), ('hold-fixture', 'examples')):
        subprocess.run(['scp', *OPTIONS, '-o', 'HostKeyAlias=10.0.0.187', str(bins / name),
                        f'strehl@{HOST}:{folder}/{sub}/{name}'], check=True, timeout=300)
    runs = {}
    for arm, extra in (('parallel', []), ('serial', ['--test-threads=1'])):
        res = remote(r'''
exe = FOLDER / 'deps' / %r
for p in (exe, FOLDER / 'examples' / 'hold-fixture'):
    p.chmod(0o700)
env = {'HOME': str(FOLDER / 'home'), 'TMPDIR': str(FOLDER / 'tmp'), 'PATH': '/usr/bin:/bin',
       'LANG': 'C.UTF-8', 'XDG_CONFIG_HOME': str(FOLDER / 'xdg/config'), 'XDG_DATA_HOME': str(FOLDER / 'xdg/data'),
       'XDG_CACHE_HOME': str(FOLDER / 'xdg/cache'), 'XDG_STATE_HOME': str(FOLDER / 'xdg/state'),
       'XDG_RUNTIME_DIR': str(FOLDER / 'xdg/runtime')}
import time
t = time.monotonic()
try:
    r = subprocess.run(['nice', '-n', '19', str(exe)] + %r, cwd=FOLDER, env=env, capture_output=True, text=True, timeout=900)
    code, out = r.returncode, r.stdout + r.stderr
except subprocess.TimeoutExpired as e:
    code, out = 'timeout', (e.stdout or b'').decode() if isinstance(e.stdout, bytes) else (e.stdout or '')
lines = out.splitlines()
keep = [l for l in lines if l.startswith('test result') or 'FAILED' in l or 'panicked' in l
        or l.startswith('running ')]
fail = out[out.find('failures:'):][:6000] if 'failures:' in out else ''
print(json.dumps({'exit': code, 'seconds': round(time.monotonic() - t, 1), 'summary': keep, 'failures': fail}))
''' % (test_bin, extra), timeout=1000)
        runs[arm] = res
        record['runs'] = runs
        save()
        print(arm, res['exit'], res['seconds'], 's', res['summary'][-1:] if res['summary'] else '')
finally:
    after = remote(r'''
import shutil, signal
left = run('pgrep', '-af', str(FOLDER))
killed = []
for line in left.splitlines():
    pid = int(line.split()[0])
    if str(FOLDER) in line:
        try:
            os.kill(pid, signal.SIGKILL); killed.append(line)
        except ProcessLookupError:
            pass
if FOLDER.exists():
    shutil.rmtree(FOLDER)
show, st = host()
print(json.dumps({'leftover_processes': killed, 'gone': not FOLDER.exists(), 'show': show, 'state': st,
                  'listing': listing()}))
''')
    record['after'] = after
    save()
    b, a = record['before']['listing'], after['listing']
    record['listing_same'] = b['sha256'] == a['sha256']
    if not record['listing_same']:
        record['listing_diff'] = sorted(set(b['rows']) ^ set(a['rows']))
    record['host_same'] = (record['before']['show'] == after['show'])
    save()
    print('after: leftovers', after['leftover_processes'], 'gone', after['gone'], 'host same', record['host_same'],
          'listing same', record['listing_same'])
    print(after['show'].replace('\n', ' '), after['state'])
