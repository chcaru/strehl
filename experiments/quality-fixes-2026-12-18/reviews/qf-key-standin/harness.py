"""Stand-in runs of renew-pairing-key.py (review qf-review-key). Never touches a real file or Pi.

python harness.py SCRIPT LABEL [SCENARIO ...]

The PC side is a scratch LOCALAPPDATA with a capture.json written here with a made-up key. The
Pi side runs in WSL as root on files under /tmp/qf-review-key (owner 1000, mode 0600), with a
stand-in systemctl and a stand-in host on 127.0.0.1:18787. Keys are made up per scenario and
never printed: the output says only which key each side holds ("old", "new", "other").
"""
import json
import os
import secrets
import shutil
import stat
import subprocess
import sys
import time

SC = r'C:\strehl-scratch\impl\qf-review-key'
ST = SC + r'\standin'
KN = ST + r'\knobs'
PC = SC + r'\pc'
SETDIR = PC + r'\Strehl'
SET = SETDIR + r'\capture.json'
PROV = SC + r'\prov'
SCRIPT, LABEL = sys.argv[1], sys.argv[2]
ONLY = sys.argv[3:]
WSL = ['wsl.exe', '-d', 'Debian', '-u', 'root', '--']
PATHENV = 'PATH=/mnt/c/strehl-scratch/impl/qf-review-key/standin/bin:/usr/local/bin:/usr/bin:/bin'
SETUP = '/mnt/c/strehl-scratch/impl/qf-review-key/standin/pi-setup.py'
TRANSPORT = WSL + ['env', PATHENV, 'python3', '-']
DROP = WSL + ['env', PATHENV, 'sh', '-c',
              'cat > /tmp/qf-review-key/run/dropped.py; '
              'setsid python3 /tmp/qf-review-key/run/dropped.py > /tmp/qf-review-key/run/dropped.out'
              ' 2>&1 < /dev/null & sleep 1; pkill -HUP -f run/dropped.py; '
              'echo "Connection to the stand-in closed by remote host." >&2; exit 255']
PISPEC = {'config': '/tmp/qf-review-key/etc/headless.json', 'lock': '/tmp/qf-review-key/run/lock'}
CONTROLLER = 'http://127.0.0.1:18787'
LOG = open(SC + r'\harness-%s.log' % LABEL, 'a', encoding='utf-8')


def out(line):
    print(line, flush=True)
    LOG.write(line + '\n')
    LOG.flush()


def pi_setup(*args, check=True):
    r = subprocess.run(WSL + ['python3', SETUP, *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError('pi_setup %s: exit %d' % (args[0], r.returncode))
    return r.stdout.replace('\0', '').strip()


def knob(name, value='1'):
    with open(os.path.join(KN, name), 'w', newline='\n') as f:
        f.write(value)


def knobs_clear():
    os.makedirs(KN, exist_ok=True)
    for n in os.listdir(KN):
        os.unlink(os.path.join(KN, n))


def write_pc(key, controller=CONTROLLER):
    if os.path.isdir(SETDIR):
        for n in os.listdir(SETDIR):
            p = os.path.join(SETDIR, n)
            if os.path.isfile(p):
                os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        shutil.rmtree(SETDIR)
    os.makedirs(SETDIR)
    cfg = {'controller': controller, 'pairing_key': key, 'lan': '10.0.0.0/24',
           'receiver_config': SC + r'\receiver\receiver.json'}
    with open(SET, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cfg, f, indent=2)
        f.write('\n')


def reset(old, twice=False):
    knobs_clear()
    pi_setup('reset', old, *(['twice'] if twice else []))
    write_pc(old)
    for _ in range(50):  # the stand-in host answers from Windows before a scenario starts
        if http(old) is not None:
            break
        time.sleep(0.2)


def env(test):
    e = dict(os.environ)
    e['LOCALAPPDATA'] = PC
    e['STREHL_KEY_RENEWAL_TEST'] = json.dumps(test)
    return e


def test_env(processes=(), drop_ops=(), pi=None):
    t = {'transport': TRANSPORT, 'drop': DROP, 'drop_ops': list(drop_ops),
         'pi': dict(PISPEC, **(pi or {})), 'processes': list(processes)}
    return t


def run(args, test, timeout=900):
    r = subprocess.run([sys.executable, SCRIPT, *args, '--host', 'pi-standin', '--settings', SET],
                       env=env(test), capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def http(key, controller=CONTROLLER):
    import urllib.request
    import urllib.error
    req = urllib.request.Request(controller + '/api/state', headers={'Authorization': 'Bearer ' + key})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except OSError:
        return None


def name(key, old, new):
    if key == old:
        return 'old'
    if new and key == new:
        return 'new'
    return 'other'


def state(old):
    """(new key or None, a line naming what each side holds)."""
    insp = json.loads(pi_setup('inspect'))
    pc_key = json.load(open(SET, encoding='utf-8'))['pairing_key']
    new = next((k for k in (pc_key, insp['key']) if k != old), None)
    host = [label for label, k in (('old', old), ('new', new)) if k and http(k) == 200]
    files = ', '.join('%s %s/%s' % (f['name'], f['uid'], f['mode']) for f in insp['files'])
    pcfiles = ', '.join(sorted(os.listdir(SETDIR)))
    line = ('PC file %s; Pi file %s; host service %s, accepts %s; Pi folder [%s]; PC folder [%s]'
            % (name(pc_key, old, new), name(insp['key'], old, new), insp['active'],
               '+'.join(host) or 'neither', files, pcfiles))
    return new, line


def leaks(text, keys):
    found = []
    for k in keys:
        if k and k in text:
            found.append('a key')
        if k and k[:16] in text:
            found.append('a key prefix')
    for w in ('127.0.0.1', 'pi-standin', 'localhost:18787'):
        if w in text:
            found.append(w)
    return sorted(set(found))


def summary(text):
    return ' | '.join(line.strip() for line in text.splitlines()
                      if line.startswith(('RESULT', 'Pi:', 'PC:', 'ALERT', 'provision'))
                      or 'Traceback' in line or 'Error' in line)[:1500]


def scenario(title, old, code, text, expect, extra=''):
    new, line = state(old)
    leak = leaks(text, [old, new])
    out('## %s [%s]' % (title, LABEL))
    out('exit %s (expected %s); %s%s' % (code, expect, line, ('; ' + extra) if extra else ''))
    out('leaks: %s' % (', '.join(leak) or 'none'))
    out('output: %s' % summary(text))
    out('')
    return new


def fresh():
    return secrets.token_hex(24)


def s_check():
    old = fresh(); reset(old)
    code, text = run(['check'], test_env())
    scenario('check on an idle stand-in', old, code, text, 0)


def acl(path):
    r = subprocess.run(['icacls', path], capture_output=True, text=True)
    lines = r.stdout.splitlines()
    return [lines[0][len(path):].strip()] + [x.strip() for x in lines[1:] if x.strip()
                                              and not x.startswith('Successfully')]


def s_renew_ok():
    old = fresh(); reset(old)
    before = acl(SET)
    code, text = run(['renew'], test_env())
    baks = [n for n in os.listdir(SETDIR) if n.endswith('.bak')]
    same = 'PC ACL: file %s the original; backup %s' % (
        'same as' if acl(SET) == before else 'DIFFERS from',
        'same as' if baks and acl(os.path.join(SETDIR, baks[0])) == before else 'DIFFERS from')
    new = scenario('renew on an idle stand-in', old, code, text, 0, same)
    code, text = run(['status'], test_env())
    out('status after: exit %s; %s; leaks %s' % (code, summary(text), leaks(text, [old, new]) or 'none'))
    stamp = baks[0].split('.key-renewal-')[1][:-4]
    code, text = run(['rollback', '--stamp', stamp], test_env())
    scenario('rollback --stamp after a pass', old, code, text, 3)


def refuse(title, plant, processes=(), expect=2):
    old = fresh(); reset(old)
    plant(old)
    code, text = run(['renew'], test_env(processes=processes))
    scenario(title, old, code, text, expect)


def s_refusals():
    refuse('refused: camera plug on', lambda o: knob('state.json', json.dumps(
        {'power': {'camera': {'on': True}, 'light': {'on': False}}})))
    refuse('refused: a hold held', lambda o: knob('state.json', json.dumps(
        {'holds': {'active': [{'name': 'heat', 'state': 'held'}]}})))
    refuse('refused: a stack scheduled', lambda o: knob('state.json', json.dumps(
        {'schedule': {'job': {'stage': 'armed'}}})))
    refuse('refused?: phase recovering, no command pending', lambda o: knob('state.json', json.dumps(
        {'phase': 'recovering'})))
    refuse('refused: a RAW in the RAM folder', lambda o: pi_setup('touch', '/tmp/qf-review-key/ram/x.ARW'))
    refuse('refused: the hold records folder holds a record', lambda o: (
        os.makedirs(SETDIR + r'\holds'), open(SETDIR + r'\holds\a.json', 'w').close()))
    refuse('refused: the Pi already on another key', lambda o: pi_setup('reset', fresh()))
    refuse('refused: the key twice in the host settings', lambda o: pi_setup('reset', o, 'twice'))
    exe = r'"C:\Users\someone\AppData\Local\Programs\Strehl\Strehl.exe"'
    default = PC + r'\Strehl\capture.json'
    refuse('refused: owner desktop open (shortcut: --capture)', lambda o: None, [exe + ' --capture'])
    refuse('refused: owner desktop open (no arguments)', lambda o: None, [exe])
    refuse('refused: hold watchdog helper', lambda o: None,
           [exe + ' --hold-watchdog "%s\\holds"' % SETDIR])
    refuse('refused?: desktop on the default settings, written with forward slashes', lambda o: None,
           [exe + ' --capture --capture-settings ' + default.replace('\\', '/')])
    refuse('refused?: desktop on a relative --capture-settings', lambda o: None,
           [exe + ' --capture --capture-settings capture.json'])
    refuse('allowed: receiver as the desktop starts it', lambda o: None,
           [exe + ' --capture-receiver --config "%s\\receiver\\receiver.json" --capture-settings "%s"'
            % (SC, default)], expect=0)
    refuse('allowed: test desktop on scratch settings', lambda o: None,
           [exe + ' --capture --capture-settings "C:\\strehl-scratch\\x\\capture.json"'], expect=0)


def s_deploy_lock():
    old = fresh(); reset(old)
    holder = subprocess.Popen(WSL + ['python3', SETUP, 'lock', '60'], stdout=subprocess.PIPE, text=True)
    holder.stdout.readline()
    try:
        code, text = run(['renew'], test_env())
    finally:
        holder.kill()
        holder.wait()
    scenario('refused: a deploy holds the settings lock', old, code, text, 2)


def s_second_idle():
    old = fresh(); reset(old)
    knob('busy-after', '3')  # reset's readiness probe counts as one
    code, text = run(['renew'], test_env())
    scenario('second idle check refuses after the write', old, code, text, 3)


def s_restart_fail():
    old = fresh(); reset(old)
    knob('restart-fail', '1')
    code, text = run(['renew'], test_env())
    scenario('the restart fails (unit stopped, systemctl exit 1)', old, code, text, 3)


def s_new_not_taken():
    old = fresh(); reset(old)
    knob('keep-key', old)
    code, text = run(['renew'], test_env())
    scenario('the host comes back on the old key', old, code, text, 3)


def s_restart_slow():
    old = fresh(); reset(old)
    knob('restart-slow', '12')
    p = subprocess.Popen([sys.executable, SCRIPT, 'renew', '--host', 'pi-standin', '--settings', SET],
                         env=env(test_env(pi={'restart_timeout': 5})), stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    time.sleep(6)
    lock = pi_setup('trylock')
    procs = json.loads(pi_setup('cmdlines'))
    winp = subprocess.run(['powershell', '-NoProfile', '-Command',
                           'Get-CimInstance Win32_Process | ForEach-Object { $_.CommandLine }'],
                          capture_output=True, text=True).stdout
    text = p.communicate(timeout=900)[0]
    in_cmd = any(old in x for x in procs) or old in winp
    out('during the restart: deploy flock on the settings file: %s; old key in a WSL or Windows '
        'command line or environment: %s' % (lock, in_cmd))
    new, line = state(old)
    out('right after exit: %s' % line)
    time.sleep(14)
    scenario('the restart hangs past its timeout (job goes on)', old, p.returncode, text, 3,
             'this line read 14 s after exit')


def s_ssh_drop():
    old = fresh(); reset(old)
    code, text = run(['renew'], test_env(drop_ops=['renew']))
    scenario('SSH session drops during the Pi run (run goes on)', old, code, text, 0)
    r = subprocess.run(WSL + ['sh', '-c', 'grep -c "^RESULT " /tmp/qf-review-key/run/dropped.out; '
                              'rm -f /tmp/qf-review-key/run/dropped.py'],
                       capture_output=True, text=True)
    out('dropped run printed a RESULT line: %s' % r.stdout.strip())


def s_pc_write_fail():
    old = fresh(); reset(old)
    os.chmod(SET, stat.S_IREAD)
    code, text = run(['renew'], test_env(), timeout=900)
    os.chmod(SET, stat.S_IWRITE | stat.S_IREAD)
    scenario('the PC settings cannot be replaced (read-only)', old, code, text, 3)


def s_pc_verify_fail():
    old = fresh(); reset(old)
    write_pc(old, 'http://localhost:18787')
    knob('fail-localhost-unless', old)
    code, text = run(['renew'], test_env())
    scenario('the PC check after the write fails (host answers 500 to the PC)', old, code, text, 3)


def s_kill_mid():
    old = fresh(); reset(old)
    knob('restart-slow', '10')
    p = subprocess.Popen([sys.executable, SCRIPT, 'renew', '--host', 'pi-standin', '--settings', SET],
                         env=env(test_env()), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True)
    time.sleep(6)
    p.kill()
    text = p.communicate()[0]
    time.sleep(10)
    scenario('the script is killed during the Pi run', old, 'killed', text, 'killed')
    baks = [n for n in os.listdir(SETDIR) if n.endswith('.bak')]
    code, text = run(['status'], test_env())
    out('status: exit %s; %s; leaks %s' % (code, summary(text), leaks(text, [old]) or 'none'))
    stamp = baks[0].split('.key-renewal-')[1][:-4]
    code, text = run(['rollback', '--stamp', stamp], test_env())
    scenario('rollback --stamp after the kill', old, code, text, 3)


def s_unreachable():
    old = fresh(); reset(old)
    code, text = run(['renew'], test_env(drop_ops=['renew', 'status']), timeout=1200)
    scenario('SSH drops and the Pi stays unreadable for status', old, code, text, 4)


def s_provision(fail=False):
    old = fresh(); reset(old)
    if os.path.isdir(PROV):
        for n in os.listdir(PROV):
            os.chmod(os.path.join(PROV, n), stat.S_IWRITE | stat.S_IREAD)
        shutil.rmtree(PROV)
    os.makedirs(PROV)
    with open(PROV + r'\headless.json', 'w', newline='\n') as f:
        json.dump({'bind': '0.0.0.0:8787', 'pairing_key': old}, f)
    with open(PROV + r'\open-pi.url', 'w', newline='\n') as f:
        f.write('[InternetShortcut]\nURL=http://192.0.2.9:8787/#key=%s\n' % old)
    if fail:
        os.chmod(PROV + r'\headless.json', stat.S_IREAD)
    code, text = run(['renew', '--provision', PROV], test_env())
    os.chmod(PROV + r'\headless.json', stat.S_IWRITE | stat.S_IREAD)
    new = scenario('renew with --provision%s' % (' (copy read-only)' if fail else ''), old, code,
                   text, 0)
    held = []
    for n in ('headless.json', 'open-pi.url'):
        t = open(os.path.join(PROV, n)).read()
        held.append('%s: %s' % (n, 'new' if new and new in t else 'old' if old in t else 'neither'))
    out('provisioning copies: %s; files %s' % ('; '.join(held), sorted(os.listdir(PROV))))
    for n in os.listdir(PROV):
        os.chmod(os.path.join(PROV, n), stat.S_IWRITE | stat.S_IREAD)
    shutil.rmtree(PROV)


def s_power_unknown():
    old = fresh(); reset(old)
    knob('power-unknown')
    code, text = run(['renew'], test_env())
    scenario('plugs unreadable (no fresh outlet reading)', old, code, text, 0)


def s_lock_during():
    old = fresh(); reset(old)
    knob('restart-slow', '15')
    p = subprocess.Popen([sys.executable, SCRIPT, 'renew', '--host', 'pi-standin', '--settings', SET],
                         env=env(test_env()), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True)
    seen = []
    t0 = time.time()
    while p.poll() is None and time.time() - t0 < 60:
        time.sleep(2)
        seen.append('%.0fs %s' % (time.time() - t0, pi_setup('trylock')))
    text = p.communicate(timeout=900)[0]
    out('deploy flock on the settings file, polled: ' + ', '.join(seen))
    scenario('a deploy tries the settings lock during the restart', old, p.returncode, text, 0)


SCENARIOS = {'lock-during': s_lock_during, 'check': s_check, 'renew': s_renew_ok, 'refusals': s_refusals,
             'deploy-lock': s_deploy_lock, 'second-idle': s_second_idle,
             'restart-fail': s_restart_fail, 'new-not-taken': s_new_not_taken,
             'restart-slow': s_restart_slow, 'ssh-drop': s_ssh_drop,
             'pc-write-fail': s_pc_write_fail, 'pc-verify-fail': s_pc_verify_fail,
             'kill-mid': s_kill_mid, 'provision': s_provision,
             'provision-fail': lambda: s_provision(True), 'power-unknown': s_power_unknown,
             'unreachable': s_unreachable}
for key in (ONLY or [k for k in SCENARIOS if k != 'unreachable']):
    SCENARIOS[key]()
knobs_clear()
