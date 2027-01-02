"""The installer on a made place, case by case. Never the real install folder.

    python -I install-trial.py T --old PACKAGE --new PACKAGE

T is a new folder. `old` is laid in as the installed Strehl, with a receiver of its own on a free port of this PC alone and three made
roll-back folders. The installer looks at the whole PC before it acts, so nobody may be at the keyboard. Ends with 1 if a line does not hold.
"""
import argparse, ctypes, hashlib, json, os, pathlib, secrets, shutil, socket, subprocess, sys, time      # noqa: E401
import psutil

HERE = pathlib.Path(__file__).resolve().parent
ask = argparse.ArgumentParser()
ask.add_argument('t', type=pathlib.Path)
ask.add_argument('--old', type=pathlib.Path, required=True)
ask.add_argument('--new', type=pathlib.Path, required=True)
ask.add_argument('--installer', type=pathlib.Path, default=HERE / 'install27.py')      # an older one, to see the cases fail
a = ask.parse_args()
T, wrong = a.t.resolve(), []
if T.exists():
    raise SystemExit('T is there already: give a new one')
HOME, RECEIPT = T / 'home', 'desktop-package.json'
INST = HOME / 'Programs' / 'Strehl'


def holds(what, true, more=''):
    print('HOLDS         ' if true else 'DOES NOT HOLD ', what, more, flush=True)
    if not true:
        wrong.append(what)


def lay(src, dst):
    dst.mkdir(parents=True)
    for f in [*(x['path'] for x in json.loads((src / RECEIPT).read_text('utf-8'))['files']), RECEIPT]:
        (dst / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / f, dst / f)


def look(at):
    return {str(p.relative_to(at)): hashlib.sha256(p.read_bytes()).hexdigest() for p in at.rglob('*') if p.is_file()}


def receivers():
    return [p.pid for p in psutil.process_iter(['exe', 'cmdline']) if (p.info['exe'] or '').lower().startswith(str(INST).lower() + os.sep)
            and '--capture-receiver' in (p.info['cmdline'] or [])]


CREATE = ctypes.windll.kernel32.CreateFileW
CREATE.restype, CREATE.argtypes = ctypes.c_void_p, [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]


class Held:
    """A file of the install that somebody has open. Others may read it until `alone` is called, and nobody from then on. It cannot be replaced."""

    def __init__(self, path):
        self.path, self.handle = str(path), CREATE(str(path), 0x80000000, 1, None, 3, 0, None)

    def alone(self):
        self.end()
        while (handle := CREATE(self.path, 0xC0000000, 0, None, 3, 0, None)) == ctypes.c_void_p(-1).value:
            time.sleep(0.005)
        self.handle = handle

    def end(self):
        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(self.handle))


def until(true, seconds):
    t0 = time.time()
    while not true() and time.time() - t0 < seconds:
        time.sleep(0.05)
    return true()


def helpers():
    """Installers and watchers of this trial that still run."""
    return [p.pid for p in psutil.process_iter(['cmdline']) if a.installer.name in ' '.join(p.info['cmdline'] or []) and str(HOME).lower() in ' '.join(p.info['cmdline']).lower()
            and 'install-trial.py' not in ' '.join(p.info['cmdline'])]


def start(mode, package):
    return subprocess.Popen([sys.executable, '-I', str(a.installer.resolve()), mode, '--package', str(package), '--root', str(HOME), '--start', str(T / 'start.ps1'),
                             '--wait', '3600', '--word', 'a trial on a made place'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def stopped(was, run):
    """Wait until the installer has stopped the receiver. A busy PC or a flag can hold it for long; without the stop a case would show nothing."""
    until(lambda: not psutil.pid_exists(was[0]) or run.poll() is not None, 3600)
    if psutil.pid_exists(was[0]):
        raise SystemExit('the installer never stopped the receiver, so this case shows nothing: %s' % (run.communicate()[0][-600:] if run.poll() is not None else 'after an hour'))


def read(text):
    try:
        return json.loads(text[text.index('{'):text.rindex('}') + 1])
    except ValueError:
        return dict(stop='NO REPORT: ' + text[-400:])


def install(mode, package, *more):
    r = subprocess.run([sys.executable, '-I', str(a.installer.resolve()), mode, '--package', str(package), '--root', str(HOME), '--start', str(T / 'start.ps1'),
                        '--wait', '0', '--word', 'a trial on a made place', *more], capture_output=True, text=True)
    try:
        said = json.loads(r.stdout[:r.stdout.rindex('}') + 1])
    except ValueError:
        said = dict(stop=r.stdout + r.stderr)
    (T / ('said-%d.json' % time.time())).write_text(json.dumps(said, indent=1), 'utf-8')
    return r.returncode, said


lay(a.old, INST)
for n in range(3):
    lay_ = INST.parent / ('Strehl-backup-2026120%d-c0-desktop-made%d' % (n + 1, n))
    lay_.mkdir()
    time.sleep(0.1)
for n in ('receiver', 'runs', 'temp', 'local'):
    (T / n).mkdir()
with socket.socket() as s:
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
(T / 'receiver/receiver.json').write_text(json.dumps({'bind': f'127.0.0.1:{port}', 'lan': '10.0.0.0/24', 'key': secrets.token_hex(24), 'folder': str(T / 'runs'), 'compress_raw': False}), 'utf-8')
(T / 'start.ps1').write_text('\n'.join([f"$env:{n}='{T / d}'" for n, d in (('LOCALAPPDATA', 'local'), ('APPDATA', 'local'), ('TEMP', 'temp'), ('TMP', 'temp'))]
                                       + [f"Start-Process -WindowStyle Hidden -FilePath '{INST / 'Strehl.exe'}' -ArgumentList '--capture-receiver','--config','{T / 'receiver/receiver.json'}'"]), 'utf-8')
subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(T / 'start.ps1')])
time.sleep(4)
try:
    first = receivers()
    holds('the made receiver runs', len(first) == 1, f'port {port}')
    old, new = look(INST), json.loads((a.new / RECEIPT).read_text('utf-8'))

    code, said = install('dry-run', a.new)
    holds('1. a dry run ends with 0', code == 0, str(said.get('stop', '')))
    holds('   and leaves every file and the receiver as they were', look(INST) == old and receivers() == first)
    holds('   and names the two oldest made roll-back folders for deletion', said.get('would_delete') == ['Strehl-backup-20261201-c0-desktop-made0', 'Strehl-backup-20261202-c0-desktop-made1'], str(said.get('would_delete')))

    bad = T / 'bad-package'
    lay(a.new, bad)
    with open(bad / 'strehl-cli.exe', 'ab') as f:
        f.write(b'x')
    code, said = install('install', bad)
    holds('2. a package that differs from its receipt is refused, and nothing changes', code == 3 and look(INST) == old and receivers() == first, said.get('stop', ''))

    shutil.copyfile(pathlib.Path(os.environ['SystemRoot']) / 'System32' / 'PING.EXE', INST / 'strehl-history.exe')      # stands for an agent at work with the install
    busy = subprocess.Popen([str(INST / 'strehl-history.exe'), '-n', '600', '127.0.0.1'], stdout=subprocess.DEVNULL, creationflags=0x08000000)
    code, said = install('install', a.new)
    holds('3. a program of the install folder that runs holds the install', code == 3 and receivers() == first and busy.pid in said.get('state', {}).get('holding', []), said.get('stop', ''))
    busy.kill()
    busy.wait()
    (INST / 'strehl-history.exe').unlink()

    lie = T / 'lying-package'      # its receipt is right for its files, and its program says another build
    lay(a.new, lie)
    d = json.loads((lie / RECEIPT).read_text('utf-8'))
    d['build_id'] = 'desktop-0000000000000000'
    (lie / RECEIPT).write_text(json.dumps(d), 'utf-8')
    code, said = install('install', lie, '--wait', '3600')
    now = receivers()
    holds('4. a failure after the copy rolls back: the old files to the byte, none more', code == 4 and look(INST) == old, str(said.get('failed')))
    holds('   and the receiver runs again on its port', len(now) == 1 and now != first and said.get('receiver_after', {}).get('ports') == [port] and said['receiver_after']['by'] == 'its start script')
    today = lambda: sorted(p.name for p in INST.parent.glob('Strehl-backup-' + time.strftime('%Y%m%d') + '*'))      # noqa: E731
    clean = lambda: not today() and not (INST.parent / 'Strehl-install.json').exists() and not helpers()      # noqa: E731
    holds('   and nothing of it stays: no copy, no note, no watcher', until(clean, 10), f'{today()} {helpers()}')

    for p in INST.parent.glob('Strehl-backup-' + time.strftime('%Y%m%d') + '*'):
        shutil.rmtree(p)      # only where the line above does not hold: so that the next case can be seen at all
    (INST / 'a note of somebody.txt').write_text('no file of the receipt')
    was, held = receivers(), Held(INST / 'a note of somebody.txt')
    held.alone()
    code, said = install('install', a.new, '--wait', '3600')
    parts = [p.name for p in INST.parent.glob('Strehl-backup-' + time.strftime('%Y%m%d') + '*')]
    holds('   a file that cannot be read while the roll-back copy is made: 3, a report, the receiver untouched, no part of a copy', code == 3 and 'nothing was changed' in
          said.get('stop', '') and receivers() == was and not parts and until(clean, 10), f'{code} {said.get("stop")} {parts}')
    held.end()
    (INST / 'a note of somebody.txt').unlink()
    for p in parts:
        shutil.rmtree(INST.parent / p)

    was, held = receivers(), Held(INST / 'README.md')
    run = start('install', a.new)
    stopped(was, run)
    held.alone()
    text = run.communicate()[0]
    said, now = read(text), receivers()
    holds('5. a file that nobody can touch from the stop on, through the whole roll-back: the receiver runs all the same', len(now) == 1 and now != was, str(said.get('stop')))
    holds('   it ends with 5 and a report that names the file', run.returncode == 5 and 'README.md' in str(said.get('rolled_back')), f'{run.returncode}')
    held.end()
    t0 = time.time()
    holds('   once it is free the watcher puts the rest right: the old files to the byte, no copy, no note', until(clean, 180) and look(INST) == old, f'{time.time() - t0:.0f} s')
    holds('   and the receiver runs', len(receivers()) == 1)

    # Strehl.exe itself. The installer is killed once the new one is in its place, and the receiver that the watcher starts runs from it.
    was, held = receivers(), Held(INST / RECEIPT)
    run = start('install', a.new)
    stopped(was, run)
    until(lambda: (INST / 'Strehl.exe').stat().st_size == (a.new / 'Strehl.exe').stat().st_size, 20)
    other = Held(INST / 'Strehl.exe')
    run.kill()
    run.wait()
    held.end()
    until(receivers, 60)
    ran, t0 = set(), time.time()
    while time.time() - t0 < 60:
        ran |= set(receivers())
        time.sleep(0.2)
    holds('5b. Strehl.exe itself is held: one receiver runs on, and is not stopped again and again', len(ran) == 1 and receivers() == list(ran), f'{len(ran)} in 60 s')
    (INST / 'busy').mkdir()
    shutil.copyfile(pathlib.Path(os.environ['SystemRoot']) / 'System32' / 'PING.EXE', INST / 'busy' / 'Strehl.exe')      # stands for a desktop that somebody opened
    busy = subprocess.Popen([str(INST / 'busy' / 'Strehl.exe'), '-n', '600', '127.0.0.1'], stdout=subprocess.DEVNULL, creationflags=0x08000000)
    other.end()
    t0 = time.time()
    while time.time() - t0 < 45:
        ran |= set(receivers())
        time.sleep(0.2)
    holds('   nobody holds it now, but a program of the install folder runs: the receiver is still left alone', len(ran) == 1 and receivers() == list(ran), f'{len(ran)} in 45 s')
    busy.kill()
    busy.wait()
    shutil.rmtree(INST / 'busy')
    t0 = time.time()
    right = until(clean, 180) and look(INST) == old and len(receivers()) == 1 and receivers() != list(ran)
    logs = sorted(pathlib.Path(r'C:\strehl-scratch\impl\qf-c27b\install').glob('watch-*.json'), key=lambda p: p.stat().st_mtime)
    said = json.loads(logs[-1].read_text('utf-8')) if logs else {}
    holds('   then the receiver is stopped once, and all is put right', right and 'receiver_stopped_at' in said, f'{time.time() - t0:.0f} s')

    for p in INST.parent.glob('Strehl-backup-' + time.strftime('%Y%m%d') + '*'):
        shutil.rmtree(p)
    was, held = receivers(), Held(INST / RECEIPT)      # the last one to be changed
    run = start('install', a.new)
    stopped(was, run)
    time.sleep(2)      # the new engine is in its place by now, and the installer tries the receipt again and again
    mixed = look(INST) != old
    run.kill()
    run.wait()
    held.end()
    holds('6. the installer killed between stop and start, with half of the files changed', mixed and not receivers())
    holds('   the watcher brings a receiver up', until(lambda: len(receivers()) == 1, 60))
    holds('   with the old files to the byte, no copy, no note', until(clean, 30) and look(INST) == old)

    for p in INST.parent.glob('Strehl-backup-' + time.strftime('%Y%m%d') + '*'):
        shutil.rmtree(p)
    was, held = receivers(), Held(INST / RECEIPT)      # the last one to be changed
    run = start('install', a.new)
    stopped(was, run)
    both = helpers()           # the watcher too, as where the power fails
    for pid in both:
        psutil.Process(pid).kill()
    run.wait()
    held.end()
    holds('7. installer and watcher killed: no receiver, and a note', len(both) == 2 and not receivers() and (INST.parent / 'Strehl-install.json').exists())
    code, said = install('dry-run', a.new)
    holds('   a dry run says so', code == 3 and 'heal' in said.get('stop', ''), said.get('stop', ''))
    code, said = install('heal', a.new)
    holds('   `heal` puts the old files back and starts the receiver', code == 0 and look(INST) == old and len(receivers()) == 1 and clean(), str(said.get('stop', '')))
    (T / 'note.json').write_text(json.dumps(dict(package='x', before='x', roll_back_folder='Strehl-backup-20260101-desktop-x', added=[], ports=[port])), 'utf-8')
    shutil.copytree(INST, INST.parent / 'Strehl-backup-20260101-desktop-x')
    shutil.copyfile(a.new / 'strehl-cli.exe', INST / 'strehl-cli.exe')
    for pid in receivers():
        psutil.Process(pid).terminate()
    shutil.copyfile(T / 'note.json', INST.parent / 'Strehl-install.json')

    code, said = install('install', a.new, '--wait', '3600')      # a receiver that has just begun starts a program of its own for a moment
    after = look(INST)
    holds('8. the same command again, over what a killed one left, heals and then installs: it ends with 0', code == 0 and said.get('back_to') == 'x', str(said.get('stop') or said.get('failed') or ''))
    holds('   every file has the hash of the receipt, and no file is left over', all(after.get(str(pathlib.Path(f['path']))) == f['sha256'] for f in new['files']) and len(after) == len(new['files']) + 1)
    holds('   the receiver runs again on its port, from the new file', len(receivers()) == 1 and said.get('receiver_after', {}).get('ports') == [port])
    kept = sorted(p.name for p in INST.parent.glob('Strehl-backup-*'))
    holds('   two roll-back folders are left, the newest', len(kept) == 2 and 'made2' in kept[0], str(kept))
    holds('   and the newest holds the old Strehl to the byte', look(INST.parent / kept[1]) == old)

    code, said = install('install', a.new)
    holds('9. the same build again is refused', code == 3, said.get('stop', ''))
finally:
    for pid in receivers() + helpers():
        psutil.Process(pid).terminate()
time.sleep(1)
holds('no receiver and no watcher of the made place is left', not receivers() and not helpers())
sys.exit(1 if wrong else 0)
